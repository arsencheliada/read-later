"""Everything the API and the worker share, built once from settings."""
from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Callable

from qdrant_client import QdrantClient
from redis import Redis
from rq import Queue

from .config import Settings
from .db import make_session_factory
from .embeddings import Embedder, HashingEmbedder, OpenAIEmbedder
from .extraction import Fetcher
from .index import ArticleIndex
from .summarize import LeadSummarizer, OpenAISummarizer, Summarizer


def utcnow() -> datetime:
    return datetime.now(timezone.utc).replace(tzinfo=None)


@dataclass
class Services:
    settings: Settings
    session_factory: Callable
    queue: Queue
    index: ArticleIndex
    fetcher: Fetcher
    summarizer: Summarizer
    clock: Callable[[], datetime] = field(default=utcnow)


def build_services(settings: Settings) -> Services:
    _, session_factory = make_session_factory(settings.database_url)
    embedder: Embedder
