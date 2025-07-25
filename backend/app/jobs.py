"""Background work, run by the RQ worker (or inline in tests)."""
import math

from .extraction import FetchError
from .models import FAILED, FETCHING, READY, Article
from .services import get_services


def process_article(article_id: int) -> str:
    services = get_services()
    with services.session_factory() as session:
        article = session.get(Article, article_id)
        if article is None:  # deleted while it was waiting in the queue
            return "gone"
        article.status, article.error = FETCHING, None
        session.commit()

        try:
            page = services.fetcher.fetch(article.url)
