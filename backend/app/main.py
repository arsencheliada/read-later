from contextlib import asynccontextmanager

from fastapi import Depends, FastAPI, HTTPException, Query, Request, Response, status
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy.orm import Session

from . import service
from .db import Base
from .schemas import (
    ArticleCreate, ArticleDetail, ArticleOut, ArticlePage, ArticlePatch, ImportIn, ImportOut, SearchHit, State, Stats, TagCount,
)
from .services import Services, build_services, set_services


def create_app(services: Services | None = None) -> FastAPI:
    if services is None:
        from .config import get_settings

        services = build_services(get_settings())
    set_services(services)

    @asynccontextmanager
    async def lifespan(_: FastAPI):
        engine = services.session_factory.kw["bind"]
        Base.metadata.create_all(engine)
        yield

    app = FastAPI(title="Read Later", version="1.0.0", lifespan=lifespan)
    app.state.services = services
    app.add_middleware(CORSMiddleware, allow_origins=services.settings.cors_list, allow_methods=["*"], allow_headers=["*"])

    def get_services_dep(request: Request) -> Services:
        return request.app.state.services

    def get_session(svc: Services = Depends(get_services_dep)):
        with svc.session_factory() as session:
            yield session

    def handle(fn, *args):
        try:
            return fn(*args)
        except service.NotFound:
            raise HTTPException(status.HTTP_404_NOT_FOUND, "Article not found")
        except service.BadRequest as exc:
            raise HTTPException(status.HTTP_422_UNPROCESSABLE_CONTENT, str(exc))

    @app.get("/healthz")
    def healthz():
        return {"ok": True}

    @app.post("/api/articles", response_model=ArticleOut)
    def add(body: ArticleCreate, response: Response, session: Session = Depends(get_session), svc: Services = Depends(get_services_dep)):
        article, created = handle(service.add_article, session, svc, body.url, body.tags)
        response.status_code = status.HTTP_201_CREATED if created else status.HTTP_200_OK
        return article

    @app.post("/api/articles/import", response_model=ImportOut)
    def import_links(body: ImportIn, session: Session = Depends(get_session), svc: Services = Depends(get_services_dep)):
        return service.import_urls(session, svc, body.text, body.tags)

    @app.get("/api/articles", response_model=ArticlePage)
    def list_(
        state: State = "unread",
        tag: str | None = None,
        q: str | None = Query(default=None, max_length=200),
        sort: str = Query(default="newest", pattern="^(newest|oldest|shortest|longest)$"),
        limit: int = Query(default=30, ge=1, le=100),
        offset: int = Query(default=0, ge=0),
        session: Session = Depends(get_session),
    ):
        items, total = service.list_articles(session, state, tag, q, sort, limit, offset)
        return {"items": items, "total": total}

    @app.get("/api/search", response_model=list[SearchHit])
    def search(
        q: str = Query(min_length=2, max_length=500),
        state: State = "all",
        tag: str | None = None,
        limit: int = Query(default=10, ge=1, le=50),
        session: Session = Depends(get_session),
        svc: Services = Depends(get_services_dep),
    ):
        results = service.semantic_search(session, svc, q, state, tag, limit)
        return [{"article": a, "score": round(h.score, 4), "snippet": h.snippet} for a, h in results]

    @app.get("/api/articles/{article_id}", response_model=ArticleDetail)
    def detail(article_id: int, session: Session = Depends(get_session)):
        return handle(service.get_article, session, article_id)

    @app.patch("/api/articles/{article_id}", response_model=ArticleOut)
    def patch(article_id: int, body: ArticlePatch, session: Session = Depends(get_session), svc: Services = Depends(get_services_dep)):
        return handle(service.update_article, session, svc, article_id, body)

    @app.delete("/api/articles/{article_id}", status_code=status.HTTP_204_NO_CONTENT)
    def delete(article_id: int, session: Session = Depends(get_session), svc: Services = Depends(get_services_dep)):
        handle(service.delete_article, session, svc, article_id)

    @app.post("/api/articles/{article_id}/refetch", response_model=ArticleOut, status_code=status.HTTP_202_ACCEPTED)
    def refetch(article_id: int, session: Session = Depends(get_session), svc: Services = Depends(get_services_dep)):
        return handle(service.refetch, session, svc, article_id)

    @app.get("/api/articles/{article_id}/related", response_model=list[SearchHit])
    def related(article_id: int, session: Session = Depends(get_session), svc: Services = Depends(get_services_dep)):
        results = handle(service.related, session, svc, article_id)
        return [{"article": a, "score": round(h.score, 4), "snippet": h.snippet} for a, h in results]

    @app.get("/api/tags", response_model=list[TagCount])
    def tags(session: Session = Depends(get_session)):
        return service.tag_counts(session)

    @app.get("/api/stats", response_model=Stats)
    def stats_(session: Session = Depends(get_session), svc: Services = Depends(get_services_dep)):
        return service.stats(session, svc)

    return app


# Nothing connects at import time (Redis and Postgres connect lazily), so building the app here is cheap.
app = create_app()
