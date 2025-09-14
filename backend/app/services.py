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
    if settings.openai_api_key:
        embedder = OpenAIEmbedder(settings.openai_api_key, settings.openai_embedding_model)
        summarizer: Summarizer = OpenAISummarizer(settings.openai_api_key, settings.openai_summary_model)
    else:
        embedder, summarizer = HashingEmbedder(), LeadSummarizer()
    qdrant = QdrantClient(location=":memory:") if settings.qdrant_url == ":memory:" else QdrantClient(url=settings.qdrant_url, api_key=settings.qdrant_api_key)
    return Services(
        settings=settings,
        session_factory=session_factory,
        queue=Queue("articles", connection=Redis.from_url(settings.redis_url)),
        index=ArticleIndex(qdrant, embedder),
        fetcher=Fetcher(settings.fetch_timeout_seconds, settings.max_page_bytes, allow_private=settings.allow_private_urls),
        summarizer=summarizer,
    )


_current: Services | None = None


def set_services(services: Services) -> None:
    global _current
    _current = services


def get_services() -> Services:
    """The RQ worker imports jobs by name, so it finds its services here (built lazily from env)."""
    global _current
    if _current is None:
        from .config import get_settings

        _current = build_services(get_settings())
    return _current
