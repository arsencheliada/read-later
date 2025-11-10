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

