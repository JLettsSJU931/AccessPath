"""Build the routing graph from the database instead of campus_graph.json.

    from db import load_graph
    from routing import find_route
    graph = load_graph()
    find_route(graph, "merion_f1_entrance", "merion_f3_hall_nw", accessible=True)
"""

from __future__ import annotations

import sys
from pathlib import Path

# Make "routing" importable whether this runs from backend/ or elsewhere.
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from routing import CampusGraph  # noqa: E402

from .connection import connect  # noqa: E402

NODE_SQL = """
SELECT id, building, floor, label, type::text AS type, accessible, canvas_x, canvas_y
FROM nodes ORDER BY id
"""
EDGE_SQL = """
SELECT source, target, distance, edge_type::text AS edge_type, accessible, is_active
FROM edges ORDER BY id
"""


def load_graph(url: str | None = None) -> CampusGraph:
    """Read nodes and edges and return a CampusGraph.

    Closed edges (is_active = false) are skipped by the router on its own.
    Closed nodes (is_active = false) are passed to graph.block_node(), so routes avoid them.
    """
    with connect(url) as conn:
        nodes = conn.execute(NODE_SQL).fetchall()
        edges = conn.execute(EDGE_SQL).fetchall()
        closed = [r["id"] for r in conn.execute("SELECT id FROM nodes WHERE NOT is_active")]

    graph = CampusGraph(nodes, edges)
    for node_id in closed:
        graph.block_node(node_id)
    return graph
