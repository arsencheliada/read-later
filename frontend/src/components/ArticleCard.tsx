import type { Article } from "../api";
import { useStore } from "../store";

export default function ArticleCard({ article, snippet, score }: { article: Article; snippet?: string; score?: number }) {
  const { patch, remove, refetch, setFilter } = useStore();
  const pending = article.status === "queued" || article.status === "fetching";
  const failed = article.status === "failed";
  const open = () => {
    if (article.status === "ready") window.location.hash = `#/a/${article.id}`;
  };

  return (
    <article className={`card ${article.is_read ? "read" : ""} ${failed ? "failed" : ""}`}>
      <div className="card-main" onClick={open}>
        <div className="meta">
          <span>{article.site ?? new URL(article.url).hostname}</span>
          {article.status === "ready" && <span>{article.reading_minutes} min</span>}
          {article.progress > 0 && article.progress < 95 && <span>{article.progress}% read</span>}
          {score !== undefined && <span className="score">match {Math.round(score * 100)}%</span>}
        </div>
        <h2>{pending ? "Fetching..." : (article.title ?? article.url)}</h2>
        {pending && <p className="muted">{article.url}</p>}
        {failed && <p className="error-text">{article.error}</p>}
        {!pending && !failed && <p className="summary">{snippet ? `"...${snippet.slice(0, 260).trim()}..."` : article.summary}</p>}
      </div>
      <div className="card-foot">
        <div className="tag-list">
          {article.tags.map((t) => (
            <button key={t} className="tag" onClick={() => setFilter({ state: "all", tag: t })}>
              {t}
            </button>
          ))}
        </div>
        <div className="card-actions">
          {failed && <button onClick={() => refetch(article.id)}>Retry</button>}
          <button title="Favorite" className={article.is_favorite ? "on" : ""} onClick={() => patch(article.id, { is_favorite: !article.is_favorite })}>
            {article.is_favorite ? "Starred" : "Star"}
          </button>
          {article.status === "ready" && (
            <button onClick={() => patch(article.id, { is_read: !article.is_read })}>{article.is_read ? "Unread" : "Done"}</button>
          )}
          <button className="danger" onClick={() => remove(article.id)}>
            Delete
          </button>
        </div>
      </div>
    </article>
  );
}
