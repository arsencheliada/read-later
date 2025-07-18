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

