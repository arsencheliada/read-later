import math

from app.embeddings import HashingEmbedder, chunk_text
from app.summarize import LeadSummarizer, OpenAISummarizer

from .conftest import serve
from .samples import DATABASE_TUNING, POSTGRES, RUNNING, SOURDOUGH


def load_library(client, web):
    ids = {}
    for slug, title, text in [
        ("bread", "Weekend baking notes", SOURDOUGH),
        ("pg", "Making slow queries fast", POSTGRES),
        ("run", "My first half marathon", RUNNING),
        ("tuning", "Notes on database tuning", DATABASE_TUNING),
    ]:
        serve(web, f"https://blog.example/{slug}", title, text)
        ids[slug] = client.post("/api/articles", json={"url": f"https://blog.example/{slug}"}).json()["id"]
    return ids


