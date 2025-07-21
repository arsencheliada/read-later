"""Vector index in Qdrant: one point per chunk, grouped back to articles at query time."""
import re
import uuid
import warnings
from dataclasses import dataclass

from qdrant_client import QdrantClient
from qdrant_client import models as qm

from .embeddings import Embedder, chunk_text


@dataclass
class Hit:
    article_id: int
    score: float
    snippet: str


class ArticleIndex:
    def __init__(self, client: QdrantClient, embedder: Embedder):
        self.client = client
        self.embedder = embedder
        # Switching embedders changes the vector size, so each one gets its own collection.
        self.collection = "articles_" + re.sub(r"[^a-z0-9]+", "_", embedder.name.lower())
        self._ensure_collection()

    def _ensure_collection(self) -> None:
        if not self.client.collection_exists(self.collection):
            self.client.create_collection(
                self.collection,
                vectors_config=qm.VectorParams(size=self.embedder.dim, distance=qm.Distance.COSINE),
            )
            with warnings.catch_warnings():  # local mode warns that payload indexes do nothing there
                warnings.simplefilter("ignore")
                self.client.create_payload_index(self.collection, "article_id", qm.PayloadSchemaType.INTEGER)

    @staticmethod
    def _point_id(article_id: int, chunk: int) -> str:
        return str(uuid.uuid5(uuid.NAMESPACE_URL, f"article:{article_id}:{chunk}"))

    @staticmethod
    def _article_filter(article_id: int) -> qm.Filter:
        return qm.Filter(must=[qm.FieldCondition(key="article_id", match=qm.MatchValue(value=article_id))])

    def index_article(self, article_id: int, title: str | None, text: str) -> int:
        self.remove_article(article_id)
        chunks = chunk_text(text)
        # The title goes into every chunk: "kubernetes" should find an article titled so
        # even if a given paragraph never repeats the word.
        inputs = [f"{title}\n\n{c}" if title else c for c in chunks]
        vectors = self.embedder.embed(inputs)
        self.client.upsert(
            self.collection,
            points=[
                qm.PointStruct(id=self._point_id(article_id, i), vector=vec, payload={"article_id": article_id, "chunk": i, "text": chunk})
                for i, (chunk, vec) in enumerate(zip(chunks, vectors))
            ],
        )
        return len(chunks)

    def remove_article(self, article_id: int) -> None:
        self.client.delete(self.collection, points_selector=qm.FilterSelector(filter=self._article_filter(article_id)))

    def _group(self, points, limit: int) -> list[Hit]:
        best: dict[int, Hit] = {}
        for p in points:
            aid = p.payload["article_id"]
            if aid not in best or p.score > best[aid].score:
                best[aid] = Hit(article_id=aid, score=p.score, snippet=p.payload["text"])
        return sorted(best.values(), key=lambda h: h.score, reverse=True)[:limit]

    def search(self, query: str, limit: int = 20, min_score: float = 0.0) -> list[Hit]:
        [vector] = self.embedder.embed([query])
        points = self.client.query_points(self.collection, query=vector, limit=limit * 5, with_payload=True).points
        return [h for h in self._group(points, limit) if h.score >= min_score]

    def related(self, article_id: int, limit: int = 5) -> list[Hit]:
        own, _ = self.client.scroll(self.collection, scroll_filter=self._article_filter(article_id), with_vectors=True, limit=200)
        if not own:
            return []
        dim = len(own[0].vector)
        centroid = [sum(p.vector[i] for p in own) / len(own) for i in range(dim)]
        points = self.client.query_points(
            self.collection,
            query=centroid,
            query_filter=qm.Filter(must_not=[qm.FieldCondition(key="article_id", match=qm.MatchValue(value=article_id))]),
            limit=limit * 5,
            with_payload=True,
        ).points
        return self._group(points, limit)
