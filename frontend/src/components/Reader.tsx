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
