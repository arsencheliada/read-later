import math

from app.embeddings import HashingEmbedder, chunk_text
from app.summarize import LeadSummarizer, OpenAISummarizer

from .conftest import serve
from .samples import DATABASE_TUNING, POSTGRES, RUNNING, SOURDOUGH


def load_library(client, web):
    ids = {}
