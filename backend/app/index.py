"""Vector index in Qdrant: one point per chunk, grouped back to articles at query time."""
import re
import uuid
import warnings
from dataclasses import dataclass

