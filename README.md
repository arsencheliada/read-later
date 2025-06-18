# Read Later

A personal read-later app. Paste a link, and a background worker downloads the page, strips the ads and menus, and keeps the clean text. You read it in a calm reader view, and later find it again by what it was about, not only by the title.

**Stack:** FastAPI · PostgreSQL (SQLAlchemy 2) · Redis + RQ · Qdrant · OpenAI embeddings · trafilatura · React 19 + TypeScript + Zustand · Vite · Docker Compose · pytest

## Features

- Save a link or paste a whole list (links are pulled out of any text, duplicates and tracking parameters are removed)
- Article text, title, site, author and reading time extracted in the background
- Short summary for every article (OpenAI when a key is set, otherwise the article's lead sentences)
- Smart search by meaning across everything you saved, with the matching passage shown
- "Related in your library" under every article
- Reader view that remembers how far you scrolled and marks the article done at the end
- Unread / Favorites / Archive, tags, sorting by length ("quick reads first")
- Weekly reading chart and minutes left in the queue

## Architecture

```
React (Zustand) ──► FastAPI ──► PostgreSQL   articles, tags, reading state
                      │
                      ├──► Redis queue ──► RQ workers ──► fetch page ──► trafilatura
                      │                        │
                      │                        ├──► summary (OpenAI or lead)
                      │                        └──► chunks ──► embeddings ──► Qdrant
                      └──► search: embed query ──► Qdrant ──► group chunks by article ──► PostgreSQL filters
```

- **Saving is instant.** The API only stores the link and queues a job. The frontend polls quietly while any article is still "fetching". Several workers can run side by side.
- **Chunks, not whole articles.** Each article is split on paragraph borders into ~1200 character chunks with a small overlap, and every chunk is embedded with the title in front. A search hit is the best matching chunk, so the result shows the exact passage, and a long article about many things is still found by any of them. Hits are grouped back into articles, then filtered by state and tags in PostgreSQL.
- **Related articles** use the average vector of an article's chunks as the query, excluding the article itself.
- **Works without an API key.** Embeddings sit behind a small interface. With `OPENAI_API_KEY` set the app uses `text-embedding-3-small`; without it, a local hashing embedder (words and word pairs hashed into 384 dimensions). The local one only matches shared words, not synonyms, but the whole app runs offline and the tests need no network. Each embedder gets its own Qdrant collection, so switching does not mix vector sizes.
- **Safe fetching.** The worker downloads any URL a user gives it, so it must not be usable to reach internal services: only http/https, `localhost`, private, link-local (cloud metadata) and `.local`/`.internal` addresses are refused. The host is resolved and checked right before the request, and redirects are followed by hand so every hop is checked again. Pages are limited to 5 MB and must be HTML.
- **Same link, one row.** URLs are normalised (lower-case host, no fragment, no `utm_*`/`fbclid`), and a unique constraint handles two saves at the same moment. Saving a known link again just adds the new tags.

## Run with Docker

```bash
cp backend/.env.example backend/.env   # optional: put OPENAI_API_KEY there
docker compose up --build
docker compose exec api python -m app.demo   # optional: 6 sample articles, no network needed
```

- App: http://localhost:5173
- API docs: http://localhost:8000/docs
- Qdrant dashboard: http://localhost:6333/dashboard

## Run locally without Docker

Needs Redis. Qdrant can run in memory for a quick look (the default), but then the API and the worker do not share the index, so start Qdrant too for real use (`docker run -p 6333:6333 qdrant/qdrant`).

```bash
cd backend
python -m venv .venv && source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -r requirements.txt
export REDIS_URL=redis://localhost:6379/0 QDRANT_URL=http://localhost:6333
uvicorn app.main:app --reload
rq worker articles --url $REDIS_URL      # second terminal
python -m app.demo                        # optional sample articles

cd frontend                               # third terminal
npm install
npm run dev
```

## Tests

```bash
cd backend
pytest
```

22 tests, no network or services needed: HTTP is mocked with `responses`, Redis with `fakeredis` (RQ runs jobs inline), Qdrant runs in local in-memory mode, and the clock and DNS are injected.

They cover extraction (boilerplate removed, metadata, reading time, summary), URL normalisation and duplicates, internal addresses refused when saving, a public name resolving to a private IP, redirects to an internal address, 404 / non-HTML / oversized / empty pages, retrying a failed article, smart search ranking and filters, related articles, re-indexing without duplicate chunks, delete removing vectors, reading progress auto-marking an article read, tags, list filters, sorting and paging, list import, stats, chunking and the summary fallback when OpenAI fails.

Also run by hand with a real Qdrant server, Redis, an RQ worker and the API: demo articles indexed, a real page saved and extracted in the background, smart search returning the right articles.

## API

| Method | Path | Description |
| --- | --- | --- |
| `POST` | `/api/articles` | `{ url, tags? }`, 201 when new, 200 when already saved |
| `POST` | `/api/articles/import` | `{ text, tags? }` → `{ added, duplicates, invalid }` |
| `GET` | `/api/articles` | `state=unread\|read\|favorites\|all`, `tag`, `q` (title/site), `sort=newest\|oldest\|shortest\|longest`, `limit`, `offset` |
| `GET` | `/api/search` | `q`, `state`, `tag`, `limit`, smart search with the matching passage |
| `GET` | `/api/articles/{id}` | Article with full text |
| `PATCH` | `/api/articles/{id}` | `{ is_read?, is_favorite?, progress?, tags? }` |
| `DELETE` | `/api/articles/{id}` | Removes the article and its vectors |
| `POST` | `/api/articles/{id}/refetch` | Download again (for failed ones) |
| `GET` | `/api/articles/{id}/related` | Similar articles from the library |
| `GET` | `/api/tags` | Tags with counts |
| `GET` | `/api/stats` | Counts, minutes in queue, reads per day for the last week |

## With more time

- Accounts, so the app can be shared
- Browser extension and a share target for saving from the phone
- Highlights and notes, searchable together with the text
- "Ask your library": answer a question from the saved articles with citations
- Alembic migrations instead of `create_all`
- Hybrid search (Qdrant sparse vectors for exact keywords plus dense vectors)
