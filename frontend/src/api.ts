const BASE = (import.meta.env.VITE_API_URL ?? "http://localhost:8000") + "/api";

export type ArticleState = "unread" | "read" | "favorites" | "all";
export type Sort = "newest" | "oldest" | "shortest" | "longest";

