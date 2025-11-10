import { useEffect, useState } from "react";
import type { Sort } from "../api";
import { useStore } from "../store";
import ArticleCard from "./ArticleCard";

const TITLES = { unread: "Unread", favorites: "Favorites", read: "Archive", all: "Everything" };

export default function ArticleList() {
  const { state, tag, sort, query, semantic, items, total, hits, loading, setFilter, setQuery, load } = useStore();
  const [text, setText] = useState(query);
  const [mode, setMode] = useState(semantic);

  // Search as you type, but not on every keystroke.
  useEffect(() => {
    if (text === query && mode === semantic) return;
    const t = setTimeout(() => setQuery(text, mode), 350);
    return () => clearTimeout(t);
  }, [text, mode, query, semantic, setQuery]);

  const searching = hits !== null;

  return (
    <section className="list">
      <div className="toolbar">
        <div className="search">
          <input placeholder={mode ? "Search by meaning, e.g. 'how to speed up a database'" : "Filter by title or site"} value={text} onChange={(e) => setText(e.target.value)} />
          <div className="switch">
            <button className={mode ? "active" : ""} onClick={() => setMode(true)}>
              Smart
            </button>
            <button className={!mode ? "active" : ""} onClick={() => setMode(false)}>
              Title
            </button>
          </div>
        </div>
      </div>

      <div className="list-head">
        <h2>
          {searching ? `Results for "${query}"` : TITLES[state]}
          {tag && <span className="chip" onClick={() => setFilter({ tag: null })}>#{tag} x</span>}
        </h2>
        {!searching && (
          <select value={sort} onChange={(e) => setFilter({ sort: e.target.value as Sort })}>
            <option value="newest">Newest</option>
            <option value="oldest">Oldest</option>
            <option value="shortest">Quick reads first</option>
            <option value="longest">Long reads first</option>
          </select>
        )}
      </div>

      {loading && items.length === 0 && !hits && <p className="muted">Loading...</p>}

      {searching ? (
        hits.length === 0 ? (
          <p className="empty">Nothing matches. Smart search looks inside the text of fetched articles.</p>
        ) : (
          hits.map((h) => <ArticleCard key={h.article.id} article={h.article} snippet={h.snippet} score={h.score} />)
        )
      ) : items.length === 0 && !loading ? (
        <p className="empty">{state === "unread" ? "Nothing left to read. Paste a link on the left to save something." : "No articles here yet."}</p>
      ) : (
        <>
          {items.map((a) => (
            <ArticleCard key={a.id} article={a} />
          ))}
          {items.length < total && (
            <button className="more" onClick={() => load({ more: true })}>
              Show more ({total - items.length})
            </button>
          )}
        </>
      )}
    </section>
  );
}
