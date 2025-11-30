import { useState, type FormEvent } from "react";
import type { ArticleState } from "../api";
import { useStore } from "../store";

const VIEWS: { key: ArticleState; label: string }[] = [
  { key: "unread", label: "Unread" },
  { key: "favorites", label: "Favorites" },
  { key: "read", label: "Archive" },
  { key: "all", label: "Everything" },
];

function SaveForm() {
  const save = useStore((s) => s.save);
  const importText = useStore((s) => s.importText);
  const [url, setUrl] = useState("");
  const [tags, setTags] = useState("");
  const [bulk, setBulk] = useState(false);
  const [busy, setBusy] = useState(false);

  const submit = async (e: FormEvent) => {
    e.preventDefault();
    if (!url.trim()) return;
    setBusy(true);
    if (bulk) {
      await importText(url);
      setUrl("");
    } else {
      const ok = await save(url.trim(), tags.split(",").map((t) => t.trim()).filter(Boolean));
      if (ok) {
        setUrl("");
        setTags("");
      }
    }
    setBusy(false);
  };

  return (
    <form className="save" onSubmit={submit}>
      {bulk ? (
        <textarea rows={5} placeholder="Paste links, one per line. Other text is ignored." value={url} onChange={(e) => setUrl(e.target.value)} />
      ) : (
        <>
          <input placeholder="Paste a link to read later" value={url} onChange={(e) => setUrl(e.target.value)} autoFocus />
          <input placeholder="Tags, comma separated (optional)" value={tags} onChange={(e) => setTags(e.target.value)} />
        </>
      )}
      <div className="save-row">
        <button className="primary" disabled={busy || !url.trim()}>
          {bulk ? "Import" : "Save"}
        </button>
        <button type="button" className="link" onClick={() => setBulk(!bulk)}>
          {bulk ? "Single link" : "Import a list"}
        </button>
      </div>
    </form>
  );
}

function WeekChart() {
  const stats = useStore((s) => s.stats);
  if (!stats) return null;
  const max = Math.max(1, ...stats.reads_by_day.map((d) => d.count));
  return (
    <div className="week">
      <div className="week-head">
        <b>{stats.read_last_7_days}</b> read this week
        <span className="muted"> · {stats.minutes_read_last_7_days} min</span>
      </div>
      <div className="bars">
        {stats.reads_by_day.map((d) => (
          <div key={d.date} title={`${d.date}: ${d.count}`}>
            <span style={{ height: `${(d.count / max) * 100}%` }} />
            <small>{new Date(d.date + "T12:00:00").toLocaleDateString("en", { weekday: "narrow" })}</small>
          </div>
        ))}
      </div>
    </div>
  );
}

export default function Sidebar() {
  const { state, tag, stats, tags, setFilter } = useStore();
  const counts: Partial<Record<ArticleState, number>> = stats ? { unread: stats.unread, favorites: stats.favorites, all: stats.total } : {};

