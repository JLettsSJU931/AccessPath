"""Tests for the routing module. Run from backend/:

    python -m unittest discover -s tests -v

The "small graph" tests always run. The "real graph" tests use
backend/data/processed/campus_graph.json (from Sean's branch) and are skipped
if that file isn't there. Point ACCESSPATH_GRAPH at it to run them anyway.
"""

import itertools
import os
import random
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from routing import CampusGraph, DEFAULT_GRAPH_PATH, RouteError, find_route  # noqa: E402


def node(nid, floor, x, y, ntype="hallway", accessible=True, building="Test"):
    return {"id": nid, "building": building, "floor": floor, "label": nid, "type": ntype,
            "accessible": accessible, "canvas_x": x, "canvas_y": y}


def edge(a, b, dist, etype="hallway", accessible=True):
    return {"source": a, "target": b, "distance": dist, "edge_type": etype,
            "accessible": accessible, "is_active": True}


def small_graph():
    """Two floors. Stairs are short, elevator is the long way round.

    floor 1:  A ---- H1 ---- S1 (stairs)         E1 (elevator)
                      \\_________________________/   (long hallway, 300)
    floor 2:  B ---- H2 ---- S2                  E2
                      \\_________________________/
    """
    nodes = [
        node("A", 1, 0, 0), node("H1", 1, 100, 0),
        node("S1", 1, 150, 0, "stairs", accessible=False),
        node("E1", 1, 400, 0, "elevator"),
        node("B", 2, 0, 0), node("H2", 2, 100, 0),
        node("S2", 2, 150, 0, "stairs", accessible=False),
        node("E2", 2, 400, 0, "elevator"),
    ]
    edges = [
        edge("A", "H1", 100), edge("H1", "S1", 50, "stairs", False), edge("H1", "E1", 300),
        edge("S1", "S2", 35, "stairs", False), edge("E1", "E2", 35, "elevator"),
        edge("B", "H2", 100), edge("H2", "S2", 50, "stairs", False), edge("H2", "E2", 300),
    ]
    return CampusGraph(nodes, edges)


def ids(result):
    return [n["id"] for n in result["path"]]


class SmallGraphTests(unittest.TestCase):
    def setUp(self):
        self.g = small_graph()

    def test_default_mode_takes_stairs(self):
        r = find_route(self.g, "A", "B")
        self.assertEqual(ids(r), ["A", "H1", "S1", "S2", "H2", "B"])
        self.assertEqual(r["distance"], 100 + 50 + 35 + 50 + 100)

    def test_accessible_mode_uses_elevator(self):
        r = find_route(self.g, "A", "B", accessible=True)
        self.assertEqual(ids(r), ["A", "H1", "E1", "E2", "H2", "B"])
        self.assertNotIn("stairs", r["edges"])
        self.assertTrue(any("elevator" in s for s in r["directions"]))

    def test_dijkstra_matches_astar(self):
        for acc in (False, True):
            a = find_route(self.g, "A", "B", accessible=acc)
            d = find_route(self.g, "A", "B", accessible=acc, algorithm="dijkstra")
            self.assertEqual(a["distance"], d["distance"])

    def test_blocked_elevator_means_no_accessible_route(self):
        self.g.block_edge("E1", "E2")
        self.assertFalse(find_route(self.g, "A", "B", accessible=True)["found"])
        # Non-accessible users can still take the stairs.
        self.assertTrue(find_route(self.g, "A", "B")["found"])
        self.g.unblock_edge("E1", "E2")
        self.assertTrue(find_route(self.g, "A", "B", accessible=True)["found"])

    def test_blocked_stairs_forces_elevator(self):
        self.g.block_node("S1")
        r = find_route(self.g, "A", "B")
        self.assertIn("E1", ids(r))

    def test_per_request_block_does_not_stick(self):
        r = find_route(self.g, "A", "B", blocked_edges=[("S1", "S2")])
        self.assertIn("E1", ids(r))
        # Next request without the block goes back to the stairs.
        self.assertIn("S1", ids(find_route(self.g, "A", "B")))

    def test_inactive_edge_is_skipped(self):
        self.g.adj["E1"]["E2"]["is_active"] = False
        self.assertFalse(find_route(self.g, "A", "B", accessible=True)["found"])

    def test_start_equals_goal(self):
        r = find_route(self.g, "A", "A")
        self.assertEqual(ids(r), ["A"])
        self.assertEqual(r["distance"], 0)

    def test_bad_inputs(self):
        with self.assertRaises(RouteError):
            find_route(self.g, "A", "NOPE")
        with self.assertRaises(RouteError):
            find_route(self.g, "S1", "B", accessible=True)
        with self.assertRaises(RouteError):
            find_route(self.g, "A", "B", algorithm="bfs")
        with self.assertRaises(KeyError):
            self.g.block_edge("A", "B")  # no such edge


def _real_graph_path():
    p = os.environ.get("ACCESSPATH_GRAPH") or DEFAULT_GRAPH_PATH
    return p if Path(p).exists() else None


@unittest.skipUnless(_real_graph_path(), "campus_graph.json not found (needs Sean's branch)")
class RealGraphTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.g = CampusGraph.from_json(_real_graph_path())
        cls.accessible_ids = [n for n, d in cls.g.nodes.items() if d["accessible"]]

    def test_astar_matches_dijkstra_on_sampled_pairs(self):
        """A* must give the same distance as Dijkstra (proves the heuristic is safe)."""
        rng = random.Random(42)
        sample = rng.sample(list(self.g.nodes), 50)
        for a, b in itertools.permutations(sample, 2):
            d = find_route(self.g, a, b, algorithm="dijkstra")
            s = find_route(self.g, a, b)
            self.assertEqual(s["distance"], d["distance"], f"{a} -> {b}")

    def test_accessible_routes_never_use_stairs(self):
        rng = random.Random(7)
        sample = rng.sample(self.accessible_ids, 50)
        for a, b in itertools.permutations(sample, 2):
            r = find_route(self.g, a, b, accessible=True)
            self.assertTrue(r["found"], f"no accessible route {a} -> {b}")
            self.assertNotIn("stairs", r["edges"])
            self.assertTrue(all(n["accessible"] for n in r["path"]))
            d = find_route(self.g, a, b, accessible=True, algorithm="dijkstra")
            self.assertEqual(r["distance"], d["distance"])

    def test_merion_accessible_route_uses_elevator(self):
        normal = find_route(self.g, "merion_f1_entrance", "merion_f3_hall_nw")
        acc = find_route(self.g, "merion_f1_entrance", "merion_f3_hall_nw", accessible=True)
        self.assertIn("stairs", normal["edges"])
        self.assertIn("elevator", acc["edges"])
        self.assertNotIn("stairs", acc["edges"])

    def test_blocking_merion_elevator_blocks_accessible_route(self):
        r = find_route(self.g, "merion_f1_entrance", "merion_f3_hall_nw", accessible=True,
                       blocked_edges=[("merion_f2_elev", "merion_f3_elev")])
        self.assertFalse(r["found"])

    def test_cross_building_route(self):
        r = find_route(self.g, "barbelin_f4_hall_w", "mandeville_f3_hall_e", accessible=True)
        self.assertTrue(r["found"])
        self.assertIn("outdoor_path", r["edges"])


if __name__ == "__main__":
    unittest.main()
