import { useEffect, useState } from "react";
import type { Sort } from "../api";
import { useStore } from "../store";
import ArticleCard from "./ArticleCard";

const TITLES = { unread: "Unread", favorites: "Favorites", read: "Archive", all: "Everything" };

