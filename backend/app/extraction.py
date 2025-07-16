"""Download a page and turn it into clean article text."""
import re
from dataclasses import dataclass
from urllib.parse import urljoin, urlsplit

import requests
import trafilatura

from .urls import UnsafeUrl, check_resolved, system_resolver

USER_AGENT = "ReadLaterBot/1.0 (+https://github.com/)"
MAX_REDIRECTS = 5


class FetchError(Exception):
    pass


@dataclass
class Extracted:
    final_url: str
    title: str | None
    site: str | None
    author: str | None
    published: str | None
    text: str


class Fetcher:
    def __init__(self, timeout: float = 10.0, max_bytes: int = 5_000_000, resolver=system_resolver, allow_private: bool = False):
        self.timeout = timeout
        self.max_bytes = max_bytes
        self.resolver = resolver
        self.allow_private = allow_private
        self.session = requests.Session()
        self.session.headers.update({"User-Agent": USER_AGENT, "Accept": "text/html,application/xhtml+xml"})

    def download(self, url: str) -> tuple[str, str]:
        """Follow redirects by hand so every hop goes through the address check."""
        for _ in range(MAX_REDIRECTS + 1):
            if not self.allow_private:
                try:
                    check_resolved(url, self.resolver)
                except UnsafeUrl as exc:
                    raise FetchError(str(exc)) from exc
            try:
                resp = self.session.get(url, timeout=self.timeout, allow_redirects=False, stream=True)
            except requests.RequestException as exc:
                raise FetchError(f"Could not download the page: {exc.__class__.__name__}") from exc
            if resp.is_redirect and resp.headers.get("Location"):
                url = urljoin(url, resp.headers["Location"])
                resp.close()
                continue
            if resp.status_code >= 400:
                raise FetchError(f"The site answered {resp.status_code}")
            ctype = resp.headers.get("Content-Type", "")
            if "html" not in ctype and "xml" not in ctype:
                raise FetchError(f"Not a web page ({ctype.split(';')[0] or 'unknown type'})")
            body = bytearray()
            for chunk in resp.iter_content(64 * 1024):
                body.extend(chunk)
                if len(body) > self.max_bytes:
                    resp.close()
                    raise FetchError("The page is too large")
            encoding = resp.encoding if "charset" in ctype.lower() else None
            return url, body.decode(encoding or "utf-8", errors="replace")
        raise FetchError("Too many redirects")

    def fetch(self, url: str) -> Extracted:
        final_url, html = self.download(url)
        return extract(final_url, html)


def _fallback_title(html: str) -> str | None:
    match = re.search(r"<title[^>]*>(.*?)</title>", html, re.I | re.S)
    return re.sub(r"\s+", " ", match.group(1)).strip() if match else None


def extract(url: str, html: str) -> Extracted:
    text = trafilatura.extract(html, url=url, include_comments=False, include_tables=False, favor_recall=True) or ""
    meta = trafilatura.extract_metadata(html, default_url=url)
    title = (meta.title if meta else None) or _fallback_title(html)
    site = (meta.sitename if meta else None) or urlsplit(url).hostname
    if site and site.startswith("www."):
        site = site[4:]
    text = re.sub(r"\n{3,}", "\n\n", text).strip()
    if len(text.split()) < 30:
        raise FetchError("Could not find article text on the page")
    return Extracted(
        final_url=url,
        title=title,
        site=site,
        author=meta.author if meta else None,
        published=meta.date if meta else None,
        text=text,
    )
