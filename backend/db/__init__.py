"""AccessPath database layer: PostGIS storage for the campus graph."""

from .connection import connect, database_url  # open a connection / read the DB address
from .loader import load_graph  # build a routing.CampusGraph from the database

__all__ = ["connect", "database_url", "load_graph"]
