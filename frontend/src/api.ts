const BASE = (import.meta.env.VITE_API_URL ?? "http://localhost:8000") + "/api";

export type ArticleState = "unread" | "read" | "favorites" | "all";
export type Sort = "newest" | "oldest" | "shortest" | "longest";

export type Article = {
  id: number;
  url: string;
  status: "queued" | "fetching" | "ready" | "failed";
  error: string | null;
  title: string | null;
  site: string | null;
  author: string | null;
  published: string | null;
  summary: string | null;
  word_count: number;
  reading_minutes: number;
  is_read: boolean;
  is_favorite: boolean;
  progress: number;
  created_at: string;
  read_at: string | null;
  tags: string[];
};
export type ArticleDetail = Article & { content: string | null };
export type SearchHit = { article: Article; score: number; snippet: string };
export type TagCount = { name: string; count: number };
export type Stats = {
  total: number;
  unread: number;
  unread_minutes: number;
  favorites: number;
  failed: number;
  read_last_7_days: number;
  minutes_read_last_7_days: number;
  reads_by_day: { date: string; count: number }[];
  top_tags: TagCount[];
};
export type ArticlePatch = Partial<Pick<Article, "is_read" | "is_favorite" | "progress" | "tags">>;

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  const resp = await fetch(BASE + path, { headers: { "Content-Type": "application/json" }, ...init });
  if (!resp.ok) {
    const body = await resp.json().catch(() => null);
    const detail = body?.detail;
    throw new Error(typeof detail === "string" ? detail : Array.isArray(detail) ? detail[0]?.msg : `Request failed (${resp.status})`);
  }
  return (resp.status === 204 ? undefined : await resp.json()) as T;
}

const qs = (params: Record<string, string | number | undefined | null>) =>
  new URLSearchParams(Object.entries(params).filter(([, v]) => v !== undefined && v !== null && v !== "").map(([k, v]) => [k, String(v)])).toString();

