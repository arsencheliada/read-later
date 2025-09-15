import re
from typing import Protocol

SENTENCE_END = re.compile(r"(?<=[.!?])\s+")


class Summarizer(Protocol):
