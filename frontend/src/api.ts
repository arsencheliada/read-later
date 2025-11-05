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

export const api = {
  list: (p: { state: ArticleState; tag?: string | null; q?: string; sort: Sort; offset?: number }) =>
    request<{ items: Article[]; total: number }>(`/articles?${qs({ ...p, limit: 30 })}`),
  search: (q: string, state: ArticleState, tag?: string | null) => request<SearchHit[]>(`/search?${qs({ q, state, tag, limit: 15 })}`),
  get: (id: number) => request<ArticleDetail>(`/articles/${id}`),
  save: (url: string, tags: string[]) => request<Article>("/articles", { method: "POST", body: JSON.stringify({ url, tags }) }),
  importText: (text: string) =>
    request<{ added: number; duplicates: number; invalid: string[] }>("/articles/import", { method: "POST", body: JSON.stringify({ text }) }),
  patch: (id: number, data: ArticlePatch) => request<Article>(`/articles/${id}`, { method: "PATCH", body: JSON.stringify(data) }),
  remove: (id: number) => request<void>(`/articles/${id}`, { method: "DELETE" }),
  refetch: (id: number) => request<Article>(`/articles/${id}/refetch`, { method: "POST" }),
  related: (id: number) => request<SearchHit[]>(`/articles/${id}/related`),
  tags: () => request<TagCount[]>("/tags"),
  stats: () => request<Stats>("/stats"),
};
