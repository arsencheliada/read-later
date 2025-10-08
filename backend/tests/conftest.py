from datetime import datetime, timedelta

import fakeredis
import pytest
import responses
from fastapi.testclient import TestClient
from qdrant_client import QdrantClient
from rq import Queue
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.config import Settings
from app.db import Base
from app.embeddings import HashingEmbedder
from app.extraction import Fetcher
from app.index import ArticleIndex
from app.main import create_app
from app.services import Services
from app.summarize import LeadSummarizer

PUBLIC_IP = "93.184.216.34"


class Clock:
    def __init__(self):
        self.now = datetime(2030, 3, 10, 9, 0)

    def advance(self, **kw):
        self.now += timedelta(**kw)

    def __call__(self):
        return self.now


class Resolver:
    """Pretend DNS: everything is public unless a test says otherwise."""

    def __init__(self):
        self.overrides: dict[str, str] = {}

    def __call__(self, host):
        return [self.overrides.get(host, PUBLIC_IP)]


def page(title: str, paragraphs: list[str]) -> str:
    body = "".join(f"<p>{p}</p>" for p in paragraphs)
    return (
        f"<html><head><title>{title} | Example Blog</title><meta property='og:site_name' content='Example Blog'></head>"
        f"<body><nav>Home About Contact</nav><article><h1>{title}</h1>{body}</article>"
        f"<footer>Copyright footer text</footer></body></html>"
    )


@pytest.fixture()
def clock():
    return Clock()


@pytest.fixture()
def resolver():
    return Resolver()


@pytest.fixture()
def services(clock, resolver):
    engine = create_engine("sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool)
    Base.metadata.create_all(engine)
    return Services(
        settings=Settings(cors_origins="http://test", max_page_bytes=200_000),
        session_factory=sessionmaker(bind=engine, expire_on_commit=False),
        queue=Queue("articles", connection=fakeredis.FakeStrictRedis(), is_async=False),
        index=ArticleIndex(QdrantClient(location=":memory:"), HashingEmbedder()),
        fetcher=Fetcher(timeout=2, max_bytes=200_000, resolver=resolver),
        summarizer=LeadSummarizer(),
        clock=clock,
    )


@pytest.fixture()
def web():
    with responses.RequestsMock(assert_all_requests_are_fired=False) as mock:
        yield mock


@pytest.fixture()
def client(services, web):
    with TestClient(create_app(services)) as c:
        yield c


def serve(web, url: str, title: str, paragraphs: list[str], status: int = 200):
    web.add(responses.GET, url, body=page(title, paragraphs), status=status, content_type="text/html; charset=utf-8")
