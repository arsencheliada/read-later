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

