import re
from datetime import timedelta

from sqlalchemy import func, or_, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from .models import FAILED, QUEUED, READY, Article, Tag, article_tags
from .services import Services
from .urls import UnsafeUrl, check_host_literal, normalize_url

URL_IN_TEXT = re.compile(r"https?://[^\s<>\"']+", re.I)


class NotFound(Exception):
    pass


class BadRequest(Exception):
    pass


def _tags(session: Session, names: list[str]) -> list[Tag]:
    if not names:
        return []
    existing = {t.name: t for t in session.scalars(select(Tag).where(Tag.name.in_(names)))}
    out = []
    for name in names:
        tag = existing.get(name)
        if tag is None:
            tag = Tag(name=name)
            session.add(tag)
        out.append(tag)
    return out


def _prepare_url(services: Services, raw: str) -> str:
    try:
        url = normalize_url(raw)
        if not services.settings.allow_private_urls:
            check_host_literal(url)
    except UnsafeUrl as exc:
        raise BadRequest(str(exc)) from exc
    return url


def _enqueue(services: Services, article_id: int) -> None:
    from .jobs import process_article

    services.queue.enqueue(process_article, article_id, job_timeout=120)


def add_article(session: Session, services: Services, raw_url: str, tags: list[str]) -> tuple[Article, bool]:
    url = _prepare_url(services, raw_url)
    existing = session.scalar(select(Article).where(Article.url == url))
    if existing:
        if tags:  # saving a link again with new tags just adds the tags
            names = sorted({t.name for t in existing.tags} | set(tags))
            existing.tags = _tags(session, names)
            session.commit()
        return existing, False
    article = Article(url=url, status=QUEUED, created_at=services.clock(), tags=_tags(session, tags))
    session.add(article)
    try:
        session.commit()
    except IntegrityError:  # the same link saved twice at the same moment
        session.rollback()
        return session.scalar(select(Article).where(Article.url == url)), False
    _enqueue(services, article.id)
    session.refresh(article)
    return article, True


def import_urls(session: Session, services: Services, text: str, tags: list[str]) -> dict:
    added = duplicates = 0
    invalid: list[str] = []
    seen: set[str] = set()
    for raw in URL_IN_TEXT.findall(text):
        raw = raw.rstrip(").,;]")
        try:
            url = _prepare_url(services, raw)
        except BadRequest:
            invalid.append(raw)
            continue
        if url in seen:
            duplicates += 1
            continue
        seen.add(url)
        _, created = add_article(session, services, url, tags)
        added += created
        duplicates += not created
    return {"added": added, "duplicates": duplicates, "invalid": invalid[:50]}


def get_article(session: Session, article_id: int) -> Article:
    article = session.get(Article, article_id)
    if article is None:
        raise NotFound
    return article


def _apply_filters(stmt, state: str, tag: str | None):
    if state == "unread":
        stmt = stmt.where(Article.is_read.is_(False))
    elif state == "read":
        stmt = stmt.where(Article.is_read.is_(True))
    elif state == "favorites":
        stmt = stmt.where(Article.is_favorite.is_(True))
    if tag:
        stmt = stmt.where(Article.tags.any(Tag.name == tag.lower()))
    return stmt


SORTS = {
    "newest": (Article.created_at.desc(), Article.id.desc()),
    "oldest": (Article.created_at.asc(), Article.id.asc()),
    "shortest": (Article.reading_minutes.asc(), Article.id.desc()),
    "longest": (Article.reading_minutes.desc(), Article.id.desc()),
}


def list_articles(session: Session, state: str, tag: str | None, q: str | None, sort: str, limit: int, offset: int):
    stmt = _apply_filters(select(Article), state, tag)
    if q:
        like = f"%{q.strip()}%"
        stmt = stmt.where(or_(Article.title.ilike(like), Article.site.ilike(like), Article.url.ilike(like)))
    total = session.scalar(select(func.count()).select_from(stmt.subquery()))
    items = session.scalars(stmt.order_by(*SORTS[sort]).limit(limit).offset(offset)).all()
    return items, total


def semantic_search(session: Session, services: Services, q: str, state: str, tag: str | None, limit: int):
    hits = services.index.search(q, limit=limit * 3)
    if not hits:
        return []
    ids = [h.article_id for h in hits]
    stmt = _apply_filters(select(Article).where(Article.id.in_(ids), Article.status == READY), state, tag)
    articles = {a.id: a for a in session.scalars(stmt)}
    return [(articles[h.article_id], h) for h in hits if h.article_id in articles][:limit]


def update_article(session: Session, services: Services, article_id: int, patch) -> Article:
    article = get_article(session, article_id)
    if patch.progress is not None:
        article.progress = patch.progress
        if patch.progress >= 95 and patch.is_read is None and not article.is_read:
            patch.is_read = True  # scrolled to the end = read
    if patch.is_read is not None and patch.is_read != article.is_read:
        article.is_read = patch.is_read
        article.read_at = services.clock() if patch.is_read else None
        if not patch.is_read:
            article.progress = 0
    if patch.is_favorite is not None:
        article.is_favorite = patch.is_favorite
    if patch.tags is not None:
        article.tags = _tags(session, patch.tags)
    session.commit()
    session.refresh(article)
    return article


def delete_article(session: Session, services: Services, article_id: int) -> None:
    article = get_article(session, article_id)
    session.delete(article)
    session.commit()
    services.index.remove_article(article_id)


def refetch(session: Session, services: Services, article_id: int) -> Article:
    article = get_article(session, article_id)
    article.status, article.error = QUEUED, None
    session.commit()
    _enqueue(services, article.id)
    session.refresh(article)
    return article


def related(session: Session, services: Services, article_id: int, limit: int = 5):
    get_article(session, article_id)
    hits = services.index.related(article_id, limit=limit)
    articles = {a.id: a for a in session.scalars(select(Article).where(Article.id.in_([h.article_id for h in hits])))}
    return [(articles[h.article_id], h) for h in hits if h.article_id in articles]


def tag_counts(session: Session) -> list[dict]:
    rows = session.execute(
        select(Tag.name, func.count(article_tags.c.article_id).label("n"))
        .join(article_tags, article_tags.c.tag_id == Tag.id)
        .group_by(Tag.name)
        .order_by(func.count(article_tags.c.article_id).desc(), Tag.name)
    )
    return [{"name": name, "count": n} for name, n in rows]


def stats(session: Session, services: Services) -> dict:
    now = services.clock()
    week_ago = now - timedelta(days=7)

    def count(*where):
        return session.scalar(select(func.count(Article.id)).where(*where)) or 0

    recent = session.execute(
        select(Article.read_at, Article.reading_minutes).where(Article.is_read.is_(True), Article.read_at >= week_ago)
    ).all()
    days = [(now - timedelta(days=i)).date() for i in range(6, -1, -1)]
    by_day = {d: 0 for d in days}
    for read_at, _ in recent:
        if read_at.date() in by_day:
            by_day[read_at.date()] += 1
    return {
        "total": count(),
        "unread": count(Article.is_read.is_(False)),
        "unread_minutes": session.scalar(select(func.coalesce(func.sum(Article.reading_minutes), 0)).where(Article.is_read.is_(False))) or 0,
        "favorites": count(Article.is_favorite.is_(True)),
        "failed": count(Article.status == FAILED),
        "read_last_7_days": len(recent),
        "minutes_read_last_7_days": sum(m for _, m in recent),
        "reads_by_day": [{"date": d.isoformat(), "count": by_day[d]} for d in days],
        "top_tags": tag_counts(session)[:8],
    }
