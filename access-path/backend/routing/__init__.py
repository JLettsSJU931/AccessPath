"""AccessPath routing module: A*/Dijkstra over campus_graph.json."""

from .graph import CampusGraph, DEFAULT_GRAPH_PATH  # the graph class and default file location
from .pathfinder import RouteError, find_route  # the route finder and its error type

# What "from routing import *" gives you
__all__ = ["CampusGraph", "DEFAULT_GRAPH_PATH", "RouteError", "find_route"]
