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


