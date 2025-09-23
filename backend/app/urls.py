"""URL normalisation and the guard that keeps the fetcher away from internal addresses."""
import ipaddress
import socket
from urllib.parse import parse_qsl, urlencode, urlsplit, urlunsplit

TRACKING_PARAMS = {"fbclid", "gclid", "yclid", "mc_cid", "mc_eid", "ref_src", "igshid"}
BLOCKED_SUFFIXES = (".local", ".internal", ".localhost", ".lan")


class UnsafeUrl(ValueError):
    pass


