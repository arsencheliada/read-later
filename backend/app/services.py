"""Everything the API and the worker share, built once from settings."""
from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Callable

