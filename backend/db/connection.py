"""Where the database is and how to connect to it."""

from __future__ import annotations

import os

import psycopg
from psycopg.rows import dict_row

# Matches the defaults in docker-compose.yml. Override with the DATABASE_URL
# environment variable (e.g. if you changed the port or password in .env).
DEFAULT_URL = "postgresql://accesspath:accesspath@localhost:5433/accesspath"


def database_url() -> str:
    return os.environ.get("DATABASE_URL", DEFAULT_URL)


def connect(url: str | None = None) -> psycopg.Connection:
    """Open a connection whose rows come back as dicts ({"id": ..., "label": ...})."""
    return psycopg.connect(url or database_url(), row_factory=dict_row)
