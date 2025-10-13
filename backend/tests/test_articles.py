import responses

from app.jobs import process_article
from app.urls import normalize_url

from .conftest import serve
from .samples import DATABASE_TUNING, POSTGRES, RUNNING, SOURDOUGH


def save(client, url, tags=None):
    return client.post("/api/articles", json={"url": url, "tags": tags or []})


def test_normalize_url():
    assert normalize_url("Example.COM/post?id=3&utm_source=x&fbclid=1#comments") == "https://example.com/post?id=3"
    assert normalize_url("http://example.com:80") == "http://example.com/"
    assert normalize_url("https://example.com:8443/a") == "https://example.com:8443/a"


