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
        except FetchError as exc:
            article.status, article.error = FAILED, str(exc)[:300]
            session.commit()
            return "failed"

        words = len(page.text.split())
        article.title = (page.title or article.url)[:500]
        article.site = (page.site or "")[:200] or None
        article.author = (page.author or "")[:200] or None
        article.published = page.published
        article.content = page.text
        article.word_count = words
        article.reading_minutes = max(1, math.ceil(words / services.settings.words_per_minute))
        article.summary = services.summarizer.summarize(article.title, page.text)

        try:
            services.index.index_article(article.id, article.title, page.text)
        except Exception as exc:  # keep the text, let the user retry indexing
            article.status, article.error = FAILED, f"Saved, but indexing failed: {exc.__class__.__name__}"
            session.commit()
            return "failed"

        article.status, article.fetched_at = READY, services.clock()
        session.commit()
        return "ready"
