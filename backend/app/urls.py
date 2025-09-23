"""URL normalisation and the guard that keeps the fetcher away from internal addresses."""
import ipaddress
import socket
from urllib.parse import parse_qsl, urlencode, urlsplit, urlunsplit

TRACKING_PARAMS = {"fbclid", "gclid", "yclid", "mc_cid", "mc_eid", "ref_src", "igshid"}
BLOCKED_SUFFIXES = (".local", ".internal", ".localhost", ".lan")


class UnsafeUrl(ValueError):
    pass


def normalize_url(raw: str) -> str:
    """Same article, same row: lower-case host, no fragment, no tracking parameters."""
    raw = raw.strip()
    if "://" not in raw:
        raw = "https://" + raw
    parts = urlsplit(raw)
    if parts.scheme.lower() not in {"http", "https"}:
        raise UnsafeUrl("Only http and https links are supported")
