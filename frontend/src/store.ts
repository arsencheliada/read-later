import { create } from "zustand";
import { api, type Article, type ArticlePatch, type ArticleState, type SearchHit, type Sort, type Stats, type TagCount } from "./api";

type Store = {
  state: ArticleState;
  tag: string | null;
  sort: Sort;
  query: string;
  semantic: boolean;
  items: Article[];
  total: number;
  hits: SearchHit[] | null;
  stats: Stats | null;
  tags: TagCount[];
  loading: boolean;
  error: string | null;
  notice: string | null;

  setFilter: (f: Partial<Pick<Store, "state" | "tag" | "sort">>) => void;
  setQuery: (q: string, semantic: boolean) => void;
  load: (opts?: { more?: boolean; quiet?: boolean }) => Promise<void>;
  loadSidebar: () => Promise<void>;
  save: (url: string, tags: string[]) => Promise<boolean>;
  importText: (text: string) => Promise<void>;
  patch: (id: number, data: ArticlePatch) => Promise<Article | null>;
  remove: (id: number) => Promise<void>;
  refetch: (id: number) => Promise<void>;
  dismiss: () => void;
};

const message = (e: unknown) => (e instanceof Error ? e.message : "Something went wrong");

export const useStore = create<Store>((set, get) => ({
  state: "unread",
  tag: null,
  sort: "newest",
  query: "",
  semantic: true,
  items: [],
  total: 0,
  hits: null,
  stats: null,
  tags: [],
  loading: false,
  error: null,
  notice: null,

  setFilter: (f) => {
    set(f);
    void get().load();
  },

  setQuery: (query, semantic) => {
    set({ query, semantic });
    void get().load();
  },

  load: async ({ more = false, quiet = false } = {}) => {
    const { state, tag, sort, query, semantic, items } = get();
    if (!quiet) set({ loading: true });
    try {
      if (query.trim().length >= 2 && semantic) {
        set({ hits: await api.search(query.trim(), state, tag), loading: false, error: null });
        return;
      }
      const page = await api.list({ state, tag, sort, q: query.trim(), offset: more ? items.length : 0 });
      set({ items: more ? [...items, ...page.items] : page.items, total: page.total, hits: null, loading: false, error: null });
    } catch (e) {
      set({ error: message(e), loading: false });
    }
  },

  loadSidebar: async () => {
    try {
      const [stats, tags] = await Promise.all([api.stats(), api.tags()]);
      set({ stats, tags });
    } catch (e) {
      set({ error: message(e) });
    }
  },

  save: async (url, tags) => {
    try {
      const before = get().stats?.total ?? 0;
      const article = await api.save(url, tags);
      await Promise.all([get().load({ quiet: true }), get().loadSidebar()]);
      const isNew = (get().stats?.total ?? 0) > before;
      set({ notice: isNew ? "Saved. Fetching the article..." : `Already in your list: ${article.title ?? article.url}`, error: null });
      return true;
    } catch (e) {
      set({ error: message(e) });
      return false;
    }
  },

  importText: async (text) => {
    try {
      const r = await api.importText(text);
      const parts = [`${r.added} added`, `${r.duplicates} already saved`];
      if (r.invalid.length) parts.push(`${r.invalid.length} skipped`);
      set({ notice: `Import: ${parts.join(", ")}`, error: null });
      await Promise.all([get().load({ quiet: true }), get().loadSidebar()]);
    } catch (e) {
      set({ error: message(e) });
    }
  },

  patch: async (id, data) => {
    try {
      const updated = await api.patch(id, data);
      set({
        items: get().items.map((a) => (a.id === id ? updated : a)),
        hits: get().hits?.map((h) => (h.article.id === id ? { ...h, article: updated } : h)) ?? null,
      });
      void get().loadSidebar();
      return updated;
    } catch (e) {
      set({ error: message(e) });
      return null;
    }
  },

  remove: async (id) => {
    try {
      await api.remove(id);
      set({ items: get().items.filter((a) => a.id !== id), hits: get().hits?.filter((h) => h.article.id !== id) ?? null, total: get().total - 1 });
      void get().loadSidebar();
    } catch (e) {
      set({ error: message(e) });
    }
  },

  refetch: async (id) => {
    try {
      const updated = await api.refetch(id);
      set({ items: get().items.map((a) => (a.id === id ? updated : a)) });
    } catch (e) {
      set({ error: message(e) });
    }
  },

  dismiss: () => set({ error: null, notice: null }),
}));

/** True while some saved link is still being downloaded, so the list keeps polling. */
export const selectPending = (s: Store) => s.items.some((a) => a.status === "queued" || a.status === "fetching");
