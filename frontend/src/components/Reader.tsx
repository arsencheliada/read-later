import { useEffect, useRef, useState } from "react";
import { api, type ArticleDetail, type SearchHit } from "../api";
import { useStore } from "../store";

export default function Reader({ id }: { id: number }) {
  const patch = useStore((s) => s.patch);
  const remove = useStore((s) => s.remove);
  const [article, setArticle] = useState<ArticleDetail | null>(null);
  const [related, setRelated] = useState<SearchHit[]>([]);
  const [failed, setFailed] = useState<string | null>(null);
  const [tagText, setTagText] = useState("");
  const lastSent = useRef(0);

  useEffect(() => {
    api.get(id).then((a) => {
      setArticle(a);
      setTagText(a.tags.join(", "));
      lastSent.current = a.progress;
      // Continue where the reader stopped last time.
      if (a.progress > 0 && a.progress < 95) {
        requestAnimationFrame(() => window.scrollTo({ top: (document.body.scrollHeight - window.innerHeight) * (a.progress / 100) }));
      } else {
        window.scrollTo({ top: 0 });
      }
    }, (e: Error) => setFailed(e.message));
    api.related(id).then(setRelated, () => setRelated([]));
  }, [id]);

  // Save reading progress every 10%, which also marks the article read at the end.
  useEffect(() => {
    if (!article) return;
    let timer: number | undefined;
    const onScroll = () => {
      window.clearTimeout(timer);
      timer = window.setTimeout(async () => {
        const scrollable = document.body.scrollHeight - window.innerHeight;
        const pct = scrollable <= 0 ? 100 : Math.min(100, Math.round((window.scrollY / scrollable) * 100));
        if (Math.abs(pct - lastSent.current) >= 10 || (pct >= 95 && lastSent.current < 95)) {
          lastSent.current = pct;
          const updated = await patch(id, { progress: pct });
          if (updated) setArticle((a) => (a ? { ...a, ...updated } : a));
        }
      }, 400);
    };
    window.addEventListener("scroll", onScroll, { passive: true });
    return () => {
      window.removeEventListener("scroll", onScroll);
      window.clearTimeout(timer);
    };
  }, [article?.id, id, patch]);

  if (failed) return <p className="empty">{failed}</p>;
  if (!article) return <p className="muted">Loading...</p>;

  const update = async (data: Parameters<typeof patch>[1]) => {
    const updated = await patch(id, data);
    if (updated) setArticle({ ...article, ...updated });
  };

  const saveTags = () => {
    const tags = tagText.split(",").map((t) => t.trim()).filter(Boolean);
    if (tags.join(",") !== article.tags.join(",")) void update({ tags });
  };

  const paragraphs = (article.content ?? "").split(/\n+/).filter((p) => p.trim());

  return (
    <div className="reader">
      <div className="progress" style={{ width: `${article.progress}%` }} />
      <div className="reader-bar">
        <button onClick={() => (window.location.hash = "")}>Back</button>
        <div className="card-actions">
          <button className={article.is_favorite ? "on" : ""} onClick={() => update({ is_favorite: !article.is_favorite })}>
            {article.is_favorite ? "Starred" : "Star"}
          </button>
          <button onClick={() => update({ is_read: !article.is_read })}>{article.is_read ? "Mark unread" : "Mark done"}</button>
          <a className="button" href={article.url} target="_blank" rel="noreferrer">
            Original
          </a>
          <button
            className="danger"
            onClick={async () => {
              await remove(id);
              window.location.hash = "";
            }}
          >
            Delete
          </button>
        </div>
      </div>

      <header>
        <div className="meta">
          <span>{article.site}</span>
          {article.author && <span>{article.author}</span>}
          {article.published && <span>{article.published}</span>}
          <span>{article.reading_minutes} min read</span>
        </div>
        <h1>{article.title}</h1>
        <input className="tag-input" value={tagText} placeholder="Add tags, comma separated" onChange={(e) => setTagText(e.target.value)} onBlur={saveTags} onKeyDown={(e) => e.key === "Enter" && saveTags()} />
      </header>

      <div className="content">
        {paragraphs.map((p, i) => (
          <p key={i}>{p}</p>
        ))}
      </div>

      {related.length > 0 && (
        <footer className="related">
          <h3>Related in your library</h3>
          {related.map((r) => (
            <a key={r.article.id} href={`#/a/${r.article.id}`}>
              <b>{r.article.title}</b>
              <span className="muted">
                {r.article.site} · {r.article.reading_minutes} min
              </span>
            </a>
          ))}
        </footer>
      )}
    </div>
  );
}
