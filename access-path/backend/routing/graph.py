"""Load campus_graph.json and keep track of what's blocked.

Edges in campus_graph.json are undirected: one record covers both directions.
"""

from __future__ import annotations  # lets us write type hints like "str | None" on older Python

import json  # reads the campus_graph.json file
import math  # math.inf (infinity) and math.hypot (straight-line distance)
import os  # reads the ACCESSPATH_GRAPH environment variable
from pathlib import Path  # builds file paths that work on Mac and Windows

# Where the graph file lives by default:
# backend/routing/graph.py -> backend/data/processed/campus_graph.json
DEFAULT_GRAPH_PATH = (
    Path(__file__).resolve().parent.parent / "data" / "processed" / "campus_graph.json"
)


def _edge_key(a: str, b: str) -> frozenset:
    # An unordered pair, so (a, b) and (b, a) count as the same edge
    return frozenset((a, b))


class CampusGraph:
    def __init__(self, nodes: list[dict], edges: list[dict]):
        # Look up any node by its id, e.g. self.nodes["merion_f1_entrance"]
        self.nodes: dict[str, dict] = {n["id"]: n for n in nodes}
        # adjacency: node_id -> {neighbor_id: edge_dict}
        # Start every node with an empty list of neighbors
        self.adj: dict[str, dict[str, dict]] = {nid: {} for nid in self.nodes}

        for e in edges:  # go through every edge in the file
            a, b = e["source"], e["target"]  # the two nodes this edge connects
            if a not in self.nodes or b not in self.nodes:  # edge points at a missing node
                raise ValueError(f"Edge {a} -> {b} points to a node that doesn't exist")
            # If the same pair appears twice, keep the shorter one.
            existing = self.adj[a].get(b)  # is there already an edge between a and b?
            if existing is None or e["distance"] < existing["distance"]:  # new, or shorter
                self.adj[a][b] = e  # a can reach b
                self.adj[b][a] = e  # b can reach a (edges go both ways)

        self.blocked_edges: set[frozenset] = set()  # edges closed until unblocked
        self.blocked_nodes: set[str] = set()  # nodes closed until unblocked (e.g. a broken elevator)
        self._scale = self._compute_heuristic_scale()  # per-building factor for the A* estimate

    # ---------- loading ----------

    @classmethod
    def from_json(cls, path: str | os.PathLike | None = None) -> "CampusGraph":
        # Use the path given, else the ACCESSPATH_GRAPH variable, else the default location
        path = path or os.environ.get("ACCESSPATH_GRAPH") or DEFAULT_GRAPH_PATH
        with open(path) as f:  # open the JSON file
            data = json.load(f)  # turn it into Python dicts and lists
        return cls(data["nodes"], data["edges"])  # build the graph from it

    # ---------- blocking (elevator out of service, hallway closed, ...) ----------

    def block_edge(self, a: str, b: str) -> None:
        """Treat the edge a<->b as infinite weight until unblocked."""
        self._require_edge(a, b)  # error if that edge doesn't exist
        self.blocked_edges.add(_edge_key(a, b))  # mark it closed

    def unblock_edge(self, a: str, b: str) -> None:
        self.blocked_edges.discard(_edge_key(a, b))  # reopen it (no error if it wasn't blocked)

    def block_node(self, node_id: str) -> None:
        """Block every edge touching this node (e.g. an elevator stop that is down)."""
        self._require_node(node_id)  # error if that node doesn't exist
        self.blocked_nodes.add(node_id)  # mark it closed

    def unblock_node(self, node_id: str) -> None:
        self.blocked_nodes.discard(node_id)  # reopen it

    def clear_blocks(self) -> None:
        self.blocked_edges.clear()  # reopen every edge
        self.blocked_nodes.clear()  # reopen every node

    # ---------- helpers used by the pathfinder ----------

    def edge_weight(
        self,
        a: str,  # node we're moving from
        b: str,  # node we're moving to
        accessible: bool = False,  # True = wheelchair mode (no stairs)
        extra_blocked_edges: set[frozenset] | None = None,  # blocked just for this one route
        extra_blocked_nodes: set[str] | None = None,  # blocked just for this one route
    ) -> float:
        """Cost of moving a -> b. Returns math.inf when the move isn't allowed."""
        e = self.adj[a].get(b)  # find the edge between a and b
        if e is None or not e.get("is_active", True):  # no edge, or the edge is turned off
            return math.inf  # infinite cost = can't go this way
        key = _edge_key(a, b)  # the unordered pair for this edge
        if key in self.blocked_edges or (extra_blocked_edges and key in extra_blocked_edges):
            return math.inf  # this edge is blocked
        for n in (a, b):  # check both ends of the edge
            if n in self.blocked_nodes or (extra_blocked_nodes and n in extra_blocked_nodes):
                return math.inf  # one of its nodes is blocked
        if accessible:  # extra rules for accessible mode
            if not e.get("accessible", True):  # the edge itself is stairs
                return math.inf
            if not self.nodes[a].get("accessible", True) or not self.nodes[b].get("accessible", True):
                return math.inf  # one end is a stairwell
        return float(e["distance"])  # allowed: cost is the edge's distance

    def heuristic(self, a: str, b: str) -> float:
        """Admissible straight-line estimate (never overestimates).

        Each building's canvas_x/canvas_y is its own 0-1000 frame, so a distance
        between two buildings is meaningless -> 0. Inside a building we scale the
        straight-line distance down so elevator/stair edges (fixed cost but some
        coordinate jump between floors) can't make it overestimate.
        """
        na, nb = self.nodes[a], self.nodes[b]  # the two nodes we're estimating between
        if na["building"] != nb["building"]:  # different buildings
            return 0.0  # no useful guess, so guess 0
        scale = self._scale.get(na["building"], 0.0)  # this building's safety factor
        if scale == 0.0:  # building isn't safe to estimate
            return 0.0
        return scale * _euclid(na, nb)  # scaled-down straight-line distance

    def _compute_heuristic_scale(self) -> dict[str, float]:
        """Per building: the smallest cost/displacement ratio over its edges (max 1).

        With that factor, h = scale * straight-line distance is a lower bound on
        any path that stays inside the building. A path that leaves through an
        outdoor edge and comes back is only safe if it re-enters at the same node,
        so buildings with more than one outdoor exit fall back to h = 0.
        """
        scale: dict[str, float] = {}  # building -> safety factor
        exits: dict[str, set[str]] = {}  # building -> nodes that lead outside
        for a, nbrs in self.adj.items():  # every node...
            for b, e in nbrs.items():  # ...and every edge out of it
                na, nb = self.nodes[a], self.nodes[b]  # both ends of the edge
                if na["building"] != nb["building"]:  # edge goes to another building
                    exits.setdefault(na["building"], set()).add(a)  # remember this exit
                    continue  # skip the rest for outdoor edges
                d = _euclid(na, nb)  # straight-line length of the edge on the map
                ratio = 1.0 if d == 0 else min(1.0, e["distance"] / d)  # real cost vs map length
                bldg = na["building"]  # which building this edge is in
                scale[bldg] = min(scale.get(bldg, 1.0), ratio)  # keep the smallest ratio seen
        for bldg, ex in exits.items():  # check each building's exits
            if len(ex) > 1:  # more than one way in and out
                scale[bldg] = 0.0  # not safe to estimate, turn the guess off
        return scale

    def _require_node(self, n: str) -> None:
        if n not in self.nodes:  # node id isn't in the graph
            raise KeyError(f"Unknown node id: {n}")

    def _require_edge(self, a: str, b: str) -> None:
        self._require_node(a)  # both nodes have to exist...
        self._require_node(b)
        if b not in self.adj[a]:  # ...and be connected
            raise KeyError(f"No edge between {a} and {b}")


def _euclid(n1: dict, n2: dict) -> float:
    # Straight-line distance between two nodes on the floor plan
    return math.hypot(n1["canvas_x"] - n2["canvas_x"], n1["canvas_y"] - n2["canvas_y"])
