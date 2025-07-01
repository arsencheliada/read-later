"""Two interchangeable embedders: OpenAI in production, a local hashing model offline and in tests."""
import hashlib
import math
import re
from typing import Protocol

TOKEN = re.compile(r"\w+", re.UNICODE)
STOPWORDS = set(
    "a an and are as at be but by can do for from has have how i if in into is it its of on or our so that the their "
    "then there these they this to was we were what when which while who will with without you your".split()
)


class Embedder(Protocol):
    name: str
    dim: int

    def embed(self, texts: list[str]) -> list[list[float]]: ...


class HashingEmbedder:
    """Feature hashing of words and word pairs. No semantics, but same words land close together,
    which is enough to run the whole app without an API key."""

    name = "hashing-384"
    dim = 384

    def _vector(self, text: str) -> list[float]:
        words = [w for w in (t.lower() for t in TOKEN.findall(text)) if w not in STOPWORDS and len(w) > 1]
        features = words + [f"{a} {b}" for a, b in zip(words, words[1:])]
        counts: dict[str, int] = {}
        for feat in features:
            counts[feat] = counts.get(feat, 0) + 1
        vec = [0.0] * self.dim
