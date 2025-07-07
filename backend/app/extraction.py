"""Download a page and turn it into clean article text."""
import re
from dataclasses import dataclass
from urllib.parse import urljoin, urlsplit

import requests
