from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator

State = Literal["unread", "read", "favorites", "all"]


def clean_tags(tags: list[str]) -> list[str]:
    seen: list[str] = []
    for tag in tags:
        t = " ".join(tag.strip().lower().lstrip("#").split())[:40]
        if t and t not in seen:
            seen.append(t)
    if len(seen) > 10:
        raise ValueError("At most 10 tags per article")
    return seen


class ArticleCreate(BaseModel):
    url: str = Field(min_length=4, max_length=2048)
    tags: list[str] = []

    _tags = field_validator("tags")(classmethod(lambda cls, v: clean_tags(v)))


class ImportIn(BaseModel):
    text: str = Field(max_length=200_000, description="Links, one per line (any other text is ignored)")
    tags: list[str] = []

    _tags = field_validator("tags")(classmethod(lambda cls, v: clean_tags(v)))


class ImportOut(BaseModel):
    added: int
    duplicates: int
    invalid: list[str]


class ArticlePatch(BaseModel):
    is_read: bool | None = None
    is_favorite: bool | None = None
    progress: int | None = Field(default=None, ge=0, le=100)
    tags: list[str] | None = None

    @field_validator("tags")
    @classmethod
    def _tags(cls, v):
        return None if v is None else clean_tags(v)


class ArticleOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    url: str
    status: str
    error: str | None
    title: str | None
    site: str | None
    author: str | None
    published: str | None
    summary: str | None
    word_count: int
    reading_minutes: int
    is_read: bool
    is_favorite: bool
    progress: int
    created_at: datetime
    read_at: datetime | None
    tags: list[str]

    @field_validator("tags", mode="before")
    @classmethod
    def _tag_names(cls, v):
        return [t if isinstance(t, str) else t.name for t in v]


class ArticleDetail(ArticleOut):
    content: str | None


class ArticlePage(BaseModel):
    items: list[ArticleOut]
    total: int


class SearchHit(BaseModel):
    article: ArticleOut
    score: float
    snippet: str


class TagCount(BaseModel):
    name: str
    count: int


class Stats(BaseModel):
    total: int
    unread: int
    unread_minutes: int
    favorites: int
    failed: int
    read_last_7_days: int
    minutes_read_last_7_days: int
    reads_by_day: list[dict]
    top_tags: list[TagCount]
