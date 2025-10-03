from datetime import datetime, timedelta

import fakeredis
import pytest
import responses
from fastapi.testclient import TestClient
from qdrant_client import QdrantClient
from rq import Queue
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

