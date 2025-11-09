import { useEffect, useState } from "react";
import type { Sort } from "../api";
import { useStore } from "../store";
import ArticleCard from "./ArticleCard";

const TITLES = { unread: "Unread", favorites: "Favorites", read: "Archive", all: "Everything" };

export default function ArticleList() {
  const { state, tag, sort, query, semantic, items, total, hits, loading, setFilter, setQuery, load } = useStore();
  const [text, setText] = useState(query);
  const [mode, setMode] = useState(semantic);

