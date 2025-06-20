from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    database_url: str = "sqlite:///./read_later.db"
    redis_url: str = "redis://localhost:6379/0"
    # ":memory:" keeps the index inside the process, handy for a quick local run.
    qdrant_url: str = ":memory:"
    qdrant_api_key: str | None = None

    # Without a key the app still works: embeddings fall back to a local hashing model
    # and summaries to the first sentences of the article.
    openai_api_key: str | None = None
    openai_embedding_model: str = "text-embedding-3-small"
    openai_summary_model: str = "gpt-4.1-mini"

    cors_origins: str = "http://localhost:5173"
    fetch_timeout_seconds: float = 10.0
    max_page_bytes: int = 5_000_000
    allow_private_urls: bool = False
    words_per_minute: int = 230

    @property
    def cors_list(self) -> list[str]:
        return [o.strip() for o in self.cors_origins.split(",") if o.strip()]


@lru_cache
def get_settings() -> Settings:
    return Settings()
