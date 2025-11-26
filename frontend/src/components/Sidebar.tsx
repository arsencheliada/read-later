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
