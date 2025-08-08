from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator

State = Literal["unread", "read", "favorites", "all"]


def clean_tags(tags: list[str]) -> list[str]:
    seen: list[str] = []
