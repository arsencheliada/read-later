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
