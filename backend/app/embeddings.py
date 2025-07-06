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
        for feat, n in counts.items():
            digest = hashlib.blake2b(feat.encode(), digest_size=8).digest()
            idx = int.from_bytes(digest[:4], "little") % self.dim
            weight = 1.0 + math.log(n)  # repeated words count, but not linearly
            vec[idx] += weight if digest[4] & 1 else -weight
        norm = math.sqrt(sum(v * v for v in vec)) or 1.0
        return [v / norm for v in vec]

    def embed(self, texts: list[str]) -> list[list[float]]:
        return [self._vector(t) for t in texts]


class OpenAIEmbedder:
    DIMS = {"text-embedding-3-small": 1536, "text-embedding-3-large": 3072}
    BATCH = 64

    def __init__(self, api_key: str, model: str):
        from openai import OpenAI

        self.client = OpenAI(api_key=api_key)
        self.model = model
        self.name = model
        self.dim = self.DIMS.get(model, 1536)

    def embed(self, texts: list[str]) -> list[list[float]]:
        out: list[list[float]] = []
        for i in range(0, len(texts), self.BATCH):
            resp = self.client.embeddings.create(model=self.model, input=texts[i:i + self.BATCH])
            out.extend(item.embedding for item in resp.data)
        return out


def chunk_text(text: str, target_chars: int = 1200, overlap_chars: int = 200) -> list[str]:
    """Split on paragraph boundaries into chunks of roughly target_chars, with a small overlap
    so a sentence near a border is still found."""
    paragraphs = [p.strip() for p in text.split("\n") if p.strip()]
    chunks: list[str] = []
    current = ""
    for para in paragraphs:
        while len(para) > target_chars:  # a single huge paragraph
            cut = para.rfind(" ", 0, target_chars)
            cut = cut if cut > target_chars // 2 else target_chars
            if current:
                chunks.append(current)
                current = ""
            chunks.append(para[:cut].strip())
            para = para[max(cut - overlap_chars, 0):].strip()
        if current and len(current) + len(para) + 1 > target_chars:
            chunks.append(current)
            tail = current[-overlap_chars:]
            space = tail.find(" ")
            current = (tail[space + 1:] if space != -1 else tail) + "\n" + para
        else:
            current = f"{current}\n{para}" if current else para
    if current:
        chunks.append(current)
    return chunks
