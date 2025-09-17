import re
from typing import Protocol

SENTENCE_END = re.compile(r"(?<=[.!?])\s+")


class Summarizer(Protocol):
    def summarize(self, title: str | None, text: str) -> str: ...


class LeadSummarizer:
    """No API key: the first sentences of the article, the way a newspaper lead works."""

    def __init__(self, max_chars: int = 320):
        self.max_chars = max_chars

