import re
from typing import Protocol

SENTENCE_END = re.compile(r"(?<=[.!?])\s+")


class Summarizer(Protocol):
    def summarize(self, title: str | None, text: str) -> str: ...


class LeadSummarizer:
    """No API key: the first sentences of the article, the way a newspaper lead works."""

    def __init__(self, max_chars: int = 320):
        self.max_chars = max_chars

    def summarize(self, title: str | None, text: str) -> str:
        first_para = next((p for p in text.split("\n") if len(p.split()) >= 8), text)
        out = ""
        for sentence in SENTENCE_END.split(first_para.strip()):
            if out and len(out) + len(sentence) + 1 > self.max_chars:
                break
            out = f"{out} {sentence}".strip()
        if len(out) > self.max_chars:
            out = out[: self.max_chars].rsplit(" ", 1)[0] + "..."
        return out


class OpenAISummarizer:
    PROMPT = (
        "Summarise the article in 2-3 plain sentences for someone deciding whether to read it. "
        "Use the article's language. No intro like 'This article'."
    )

    def __init__(self, api_key: str, model: str, max_input_chars: int = 12_000):
        from openai import OpenAI

        self.client = OpenAI(api_key=api_key)
        self.model = model
        self.max_input_chars = max_input_chars
        self.fallback = LeadSummarizer()

    def summarize(self, title: str | None, text: str) -> str:
        try:
            resp = self.client.chat.completions.create(
                model=self.model,
                messages=[
                    {"role": "system", "content": self.PROMPT},
                    {"role": "user", "content": f"Title: {title or '-'}\n\n{text[: self.max_input_chars]}"},
                ],
                temperature=0.2,
                max_tokens=180,
            )
            return (resp.choices[0].message.content or "").strip() or self.fallback.summarize(title, text)
        except Exception:
            # A summary is nice to have; a failed call must not fail the whole article.
            return self.fallback.summarize(title, text)
