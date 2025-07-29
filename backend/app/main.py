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
