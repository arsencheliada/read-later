import type { Article } from "../api";
import { useStore } from "../store";

export default function ArticleCard({ article, snippet, score }: { article: Article; snippet?: string; score?: number }) {
  const { patch, remove, refetch, setFilter } = useStore();
  const pending = article.status === "queued" || article.status === "fetching";
  const failed = article.status === "failed";
  const open = () => {
