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
