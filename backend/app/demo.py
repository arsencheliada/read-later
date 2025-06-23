"""Fill an empty library with a few articles without touching the network:
python -m app.demo"""
import math

from sqlalchemy import select

from .db import Base
from .models import READY, Article, Tag
