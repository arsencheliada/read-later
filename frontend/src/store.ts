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
