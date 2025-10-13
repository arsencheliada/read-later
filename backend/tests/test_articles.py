import responses

from app.jobs import process_article
from app.urls import normalize_url

from .conftest import serve
from .samples import DATABASE_TUNING, POSTGRES, RUNNING, SOURDOUGH


def save(client, url, tags=None):
    return client.post("/api/articles", json={"url": url, "tags": tags or []})


