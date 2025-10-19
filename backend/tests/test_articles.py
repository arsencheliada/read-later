import responses

from app.jobs import process_article
from app.urls import normalize_url

from .conftest import serve
from .samples import DATABASE_TUNING, POSTGRES, RUNNING, SOURDOUGH


def save(client, url, tags=None):
    return client.post("/api/articles", json={"url": url, "tags": tags or []})


def test_normalize_url():
    assert normalize_url("Example.COM/post?id=3&utm_source=x&fbclid=1#comments") == "https://example.com/post?id=3"
    assert normalize_url("http://example.com:80") == "http://example.com/"
    assert normalize_url("https://example.com:8443/a") == "https://example.com:8443/a"


def test_saving_a_link_fetches_and_extracts_the_article(client, web):
    serve(web, "https://blog.example/sourdough", "Baking sourdough at home", SOURDOUGH)
    resp = save(client, "https://blog.example/sourdough?utm_campaign=news", ["Baking", "#bread"])
    assert resp.status_code == 201
    article = client.get(f"/api/articles/{resp.json()['id']}").json()
    assert article["status"] == "ready"
    assert article["title"] == "Baking sourdough at home"
    assert article["site"] == "Example Blog"
    assert article["url"] == "https://blog.example/sourdough"
    assert "dutch oven" in article["content"]
    assert "Copyright footer" not in article["content"]  # boilerplate is stripped
    assert article["word_count"] > 80 and article["reading_minutes"] == 1
    assert article["summary"].startswith("A sourdough starter is a living culture")
    assert article["tags"] == ["baking", "bread"]


def test_same_link_again_returns_existing_and_merges_tags(client, web):
    serve(web, "https://blog.example/pg", "Postgres indexes", POSTGRES)
    first = save(client, "https://blog.example/pg", ["db"]).json()
    again = save(client, "https://BLOG.example/pg?utm_source=twitter#top", ["postgres"])
    assert again.status_code == 200
    assert again.json()["id"] == first["id"]
    assert again.json()["tags"] == ["db", "postgres"]
    assert client.get("/api/articles").json()["total"] == 1


def test_internal_addresses_are_refused(client):
    for url in ["http://localhost:8000/admin", "http://10.0.0.5/", "http://169.254.169.254/latest/meta-data", "ftp://example.com/x", "http://printer.local/"]:
        assert save(client, url).status_code == 422, url


def test_hostname_that_resolves_to_a_private_ip_fails_at_fetch_time(client, web, resolver):
    resolver.overrides["sneaky.example"] = "192.168.1.1"
    serve(web, "https://sneaky.example/", "Should not be read", SOURDOUGH)
    article = save(client, "https://sneaky.example/").json()
    assert article["status"] == "failed"
    assert "internal address" in article["error"]
    assert len(web.calls) == 0  # never even connected


def test_redirects_are_checked_on_every_hop(client, web, resolver):
    web.add(responses.GET, "https://short.example/a", status=301, headers={"Location": "https://blog.example/running"})
    serve(web, "https://blog.example/running", "Training for a 10k", RUNNING)
    assert save(client, "https://short.example/a").json()["status"] == "ready"

    resolver.overrides["metadata.example"] = "169.254.169.254"
    web.add(responses.GET, "https://short.example/b", status=302, headers={"Location": "http://metadata.example/latest"})
    bad = save(client, "https://short.example/b").json()
    assert bad["status"] == "failed" and "internal" in bad["error"]


def test_failures_are_reported_and_can_be_retried(client, web):
    web.add(responses.GET, "https://blog.example/missing", status=404, body="nope")
    article = save(client, "https://blog.example/missing").json()
    assert article["status"] == "failed" and article["error"] == "The site answered 404"

    web.replace(responses.GET, "https://blog.example/missing", body=__import__("tests.conftest", fromlist=["page"]).page("Back online", RUNNING), content_type="text/html")
    retried = client.post(f"/api/articles/{article['id']}/refetch")
    assert retried.status_code == 202
    assert retried.json()["status"] == "ready"
    assert retried.json()["error"] is None


def test_non_html_and_oversized_pages_fail(client, web):
    web.add(responses.GET, "https://files.example/report.pdf", body=b"%PDF-1.7", content_type="application/pdf")
    assert "Not a web page" in save(client, "https://files.example/report.pdf").json()["error"]

    serve(web, "https://blog.example/huge", "Huge", ["word " * 60_000])
    assert save(client, "https://blog.example/huge").json()["error"] == "The page is too large"

    web.add(responses.GET, "https://blog.example/empty", body="<html><body><p>Hi</p></body></html>", content_type="text/html")
    assert save(client, "https://blog.example/empty").json()["error"] == "Could not find article text on the page"


def test_job_for_deleted_article_is_a_no_op(client, web, services):
    assert process_article(999) == "gone"


def test_patch_read_state_progress_and_tags(client, web, clock):
    serve(web, "https://blog.example/pg", "Postgres indexes", POSTGRES)
    aid = save(client, "https://blog.example/pg", ["db"]).json()["id"]

    halfway = client.patch(f"/api/articles/{aid}", json={"progress": 50}).json()
    assert halfway["progress"] == 50 and halfway["is_read"] is False

    clock.advance(minutes=5)
    done = client.patch(f"/api/articles/{aid}", json={"progress": 100}).json()
    assert done["is_read"] is True and done["read_at"] == "2030-03-10T09:05:00"

    reset = client.patch(f"/api/articles/{aid}", json={"is_read": False, "is_favorite": True, "tags": ["SQL", " sql ", "perf"]}).json()
    assert reset["is_read"] is False and reset["read_at"] is None and reset["progress"] == 0
    assert reset["is_favorite"] is True
    assert reset["tags"] == ["perf", "sql"]
    assert client.get("/api/tags").json() == [{"name": "perf", "count": 1}, {"name": "sql", "count": 1}]


def test_tag_validation(client):
    assert save(client, "https://blog.example/x", [f"t{i}" for i in range(11)]).status_code == 422


def test_list_filters_sorting_keyword_and_paging(client, web, clock):
    for slug, title, text in [("bread", "Sourdough", SOURDOUGH), ("pg", "Postgres indexes", POSTGRES), ("run", "Running plan", RUNNING * 4)]:
        serve(web, f"https://blog.example/{slug}", title, text)
        save(client, f"https://blog.example/{slug}", ["tech"] if slug == "pg" else [])
        clock.advance(hours=1)
    ids = {a["title"]: a["id"] for a in client.get("/api/articles?state=all").json()["items"]}
    client.patch(f"/api/articles/{ids['Sourdough']}", json={"is_read": True})
    client.patch(f"/api/articles/{ids['Running plan']}", json={"is_favorite": True})

    titles = lambda qs: [a["title"] for a in client.get(f"/api/articles?{qs}").json()["items"]]
    assert titles("") == ["Running plan", "Postgres indexes"]  # default: unread, newest first
    assert titles("state=all&sort=oldest") == ["Sourdough", "Postgres indexes", "Running plan"]
    assert titles("state=all&sort=longest")[0] == "Running plan"
    assert titles("state=read") == ["Sourdough"]
    assert titles("state=favorites") == ["Running plan"]
    assert titles("state=all&tag=tech") == ["Postgres indexes"]
    assert titles("state=all&q=postgres") == ["Postgres indexes"]
    page2 = client.get("/api/articles?state=all&limit=2&offset=2").json()
    assert page2["total"] == 3 and len(page2["items"]) == 1
    assert "content" not in page2["items"][0]  # list stays light


def test_import_from_pasted_text(client, web):
    serve(web, "https://blog.example/bread", "Sourdough", SOURDOUGH)
    serve(web, "https://blog.example/pg", "Postgres", POSTGRES)
    text = """My reading list:
    - https://blog.example/bread
    - (https://blog.example/pg).
    - https://blog.example/bread?utm_source=mail
    - http://127.0.0.1/secret
    """
    result = client.post("/api/articles/import", json={"text": text, "tags": ["imported"]}).json()
    assert result == {"added": 2, "duplicates": 1, "invalid": ["http://127.0.0.1/secret"]}
    assert client.get("/api/articles?tag=imported").json()["total"] == 2


def test_delete(client, web):
    serve(web, "https://blog.example/bread", "Sourdough", SOURDOUGH)
    aid = save(client, "https://blog.example/bread").json()["id"]
    assert client.delete(f"/api/articles/{aid}").status_code == 204
    assert client.get(f"/api/articles/{aid}").status_code == 404
    assert client.get("/api/search?q=sourdough starter").json() == []
    assert client.delete(f"/api/articles/{aid}").status_code == 404


def test_stats(client, web, clock):
    serve(web, "https://blog.example/bread", "Sourdough", SOURDOUGH)
    serve(web, "https://blog.example/run", "Running", RUNNING * 3)
    a = save(client, "https://blog.example/bread", ["food"]).json()
    save(client, "https://blog.example/run", ["sport", "food"])
    web.add(responses.GET, "https://blog.example/gone", status=410)
    save(client, "https://blog.example/gone")
    client.patch(f"/api/articles/{a['id']}", json={"is_read": True})

    stats = client.get("/api/stats").json()
    assert stats["total"] == 3 and stats["unread"] == 2 and stats["failed"] == 1
    assert stats["unread_minutes"] == 2
    assert stats["read_last_7_days"] == 1 and stats["minutes_read_last_7_days"] == 1
    assert stats["reads_by_day"][-1] == {"date": "2030-03-10", "count": 1}
    assert len(stats["reads_by_day"]) == 7
    assert stats["top_tags"][0] == {"name": "food", "count": 2}
