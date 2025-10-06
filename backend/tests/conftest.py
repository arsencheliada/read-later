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


