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


def test_search_finds_articles_by_content_not_just_title(client, web):
    ids = load_library(client, web)
    hits = client.get("/api/search", params={"q": "wild yeast starter flour"}).json()
    assert hits[0]["article"]["id"] == ids["bread"]
    assert "yeast" in hits[0]["snippet"]

    hits = client.get("/api/search", params={"q": "index scan query planner"}).json()
    assert {h["article"]["id"] for h in hits[:2]} == {ids["pg"], ids["tuning"]}
    assert hits[0]["score"] >= hits[-1]["score"]


def test_search_respects_filters(client, web):
    ids = load_library(client, web)
    client.patch(f"/api/articles/{ids['pg']}", json={"is_read": True, "tags": ["work"]})
    unread = client.get("/api/search", params={"q": "index scan query planner", "state": "unread"}).json()
    assert ids["pg"] not in [h["article"]["id"] for h in unread]
    tagged = client.get("/api/search", params={"q": "index scan", "tag": "work"}).json()
    assert [h["article"]["id"] for h in tagged] == [ids["pg"]]


def test_related_articles(client, web):
    ids = load_library(client, web)
    related = client.get(f"/api/articles/{ids['pg']}/related").json()
    assert related[0]["article"]["id"] == ids["tuning"]
    assert ids["pg"] not in [r["article"]["id"] for r in related]
    assert client.get("/api/articles/999/related").status_code == 404


def test_refetch_reindexes_without_duplicates(client, web, services):
    ids = load_library(client, web)
    client.post(f"/api/articles/{ids['bread']}/refetch")
    points, _ = services.index.client.scroll(services.index.collection, limit=1000)
    chunks_for_bread = [p for p in points if p.payload["article_id"] == ids["bread"]]
    assert len(chunks_for_bread) == len({p.payload["chunk"] for p in chunks_for_bread})


def test_chunking_keeps_all_text_with_overlap():
    paragraphs = [f"Paragraph {i} " + "lorem ipsum dolor " * 20 for i in range(12)]
    text = "\n".join(paragraphs)
    chunks = chunk_text(text, target_chars=800, overlap_chars=150)
    assert len(chunks) > 3
    assert all(len(c) <= 800 + 400 for c in chunks)
    for i in range(12):
        assert any(f"Paragraph {i} " in c for c in chunks)
    one_long = chunk_text("word " * 1000, target_chars=500, overlap_chars=100)
    assert len(one_long) >= 9 and all(len(c) <= 500 for c in one_long)


def test_hashing_embedder_is_deterministic_and_normalised():
    emb = HashingEmbedder()
    a, b, c = emb.embed(["postgres index scan", "postgres index scan", "baking bread at home"])
    assert a == b and len(a) == emb.dim
    assert math.isclose(sum(x * x for x in a), 1.0, rel_tol=1e-9)
    assert sum(x * y for x, y in zip(a, c)) < 0.5


def test_lead_summary_and_openai_fallback():
    text = "Short.\nThe first real paragraph has enough words to count as a lead. It goes on for a while. " + "More text here. " * 40
    lead = LeadSummarizer(max_chars=120).summarize("T", text)
    assert lead.startswith("The first real paragraph") and len(lead) <= 123

    summarizer = OpenAISummarizer.__new__(OpenAISummarizer)
    summarizer.model, summarizer.max_input_chars, summarizer.fallback = "m", 1000, LeadSummarizer()

    class Broken:
        class chat:
            class completions:
                @staticmethod
                def create(**_):
                    raise TimeoutError

    summarizer.client = Broken()
    assert summarizer.summarize("T", text).startswith("The first real paragraph")
