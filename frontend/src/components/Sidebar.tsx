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
