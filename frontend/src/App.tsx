import { useEffect, useState } from "react";
import { selectPending, useStore } from "./store";
import Sidebar from "./components/Sidebar";
import ArticleList from "./components/ArticleList";
import Reader from "./components/Reader";

const readRoute = () => {
  const m = window.location.hash.match(/^#\/a\/(\d+)/);
  return m ? Number(m[1]) : null;
};

export default function App() {
  const [openId, setOpenId] = useState<number | null>(readRoute);
  const { load, loadSidebar, error, notice, dismiss } = useStore();
  const pending = useStore(selectPending);

  useEffect(() => {
    const onHash = () => setOpenId(readRoute());
    window.addEventListener("hashchange", onHash);
    void load();
    void loadSidebar();
    return () => window.removeEventListener("hashchange", onHash);
  }, [load, loadSidebar]);

  // While a link is being fetched in the background, refresh quietly until it is done.
  useEffect(() => {
    if (!pending) return;
    const t = setInterval(() => {
      void load({ quiet: true });
      void loadSidebar();
    }, 2000);
    return () => clearInterval(t);
  }, [pending, load, loadSidebar]);

  useEffect(() => {
    if (!notice) return;
    const t = setTimeout(dismiss, 4000);
    return () => clearTimeout(t);
  }, [notice, dismiss]);

  return (
    <div className="layout">
      <Sidebar />
      <main>
        {(error || notice) && (
          <div className={error ? "toast error" : "toast"} onClick={dismiss}>
            {error ?? notice}
          </div>
        )}
        {openId ? <Reader id={openId} key={openId} /> : <ArticleList />}
      </main>
    </div>
  );
}
