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
    if not parts.hostname:
        raise UnsafeUrl("The link has no host")
    host = parts.hostname.lower().rstrip(".")
    netloc = host if parts.port in (None, 80, 443) else f"{host}:{parts.port}"
    query = [
        (k, v) for k, v in parse_qsl(parts.query, keep_blank_values=True)
        if not k.lower().startswith("utm_") and k.lower() not in TRACKING_PARAMS
    ]
    path = parts.path or "/"
    return urlunsplit((parts.scheme.lower(), netloc, path, urlencode(query), ""))


def _blocked_ip(ip: ipaddress.IPv4Address | ipaddress.IPv6Address) -> bool:
    return ip.is_private or ip.is_loopback or ip.is_link_local or ip.is_reserved or ip.is_multicast or ip.is_unspecified


def check_host_literal(url: str) -> None:
    """Cheap check when a link is added, before anything is resolved."""
    host = (urlsplit(url).hostname or "").lower()
    if host == "localhost" or host.endswith(BLOCKED_SUFFIXES):
        raise UnsafeUrl("Internal addresses are not allowed")
    try:
        ip = ipaddress.ip_address(host)
    except ValueError:
        return
    if _blocked_ip(ip):
        raise UnsafeUrl("Internal addresses are not allowed")


def system_resolver(host: str) -> list[str]:
    return [info[4][0] for info in socket.getaddrinfo(host, None)]


def check_resolved(url: str, resolver=system_resolver) -> None:
    """Run again right before every request (and every redirect), so DNS tricks do not get through."""
    check_host_literal(url)
    host = urlsplit(url).hostname or ""
    try:
        addresses = resolver(host)
    except OSError as exc:
        raise UnsafeUrl(f"Could not resolve {host}") from exc
    for address in addresses:
        if _blocked_ip(ipaddress.ip_address(address.split("%")[0])):
            raise UnsafeUrl("The link points to an internal address")
