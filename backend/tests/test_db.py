"""Database tests. Run from backend/ with the Docker database up and seeded:

    docker compose up -d && python -m db seed
    python -m unittest tests.test_db -v

Skipped automatically if psycopg isn't installed or the database isn't reachable.
"""

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from routing import CampusGraph, find_route  # noqa: E402

try:
    from db import connect, load_graph
    with connect() as _c:
        _c.execute("SELECT 1 FROM nodes LIMIT 1")
    DB_ERROR = None
except Exception as e:  # no psycopg, DB not running, or schema missing
    DB_ERROR = str(e).splitlines()[0] if str(e) else type(e).__name__


@unittest.skipIf(DB_ERROR, f"database not available: {DB_ERROR}")
class DatabaseGraphTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.db_graph = load_graph()
        cls.json_graph = CampusGraph.from_json()

    def test_same_nodes(self):
        self.assertEqual(set(self.db_graph.nodes), set(self.json_graph.nodes))
        for nid, n in self.json_graph.nodes.items():
            d = self.db_graph.nodes[nid]
            for key in ("building", "floor", "label", "type", "accessible", "canvas_x", "canvas_y"):
                self.assertEqual(d[key], n[key], f"{nid}.{key}")

    def test_same_edges(self):
        def edges(g):
            return {(frozenset((a, b)), e["distance"], e["edge_type"], e["accessible"])
                    for a, nbrs in g.adj.items() for b, e in nbrs.items()}
        self.assertEqual(edges(self.db_graph), edges(self.json_graph))

    def test_same_routes(self):
        pairs = [("merion_f1_entrance", "merion_f3_hall_nw"),
                 ("merion_f1_entrance", "barbelin_f4_hall_e"),
                 ("bellarmine_f1_hall_e", "mandeville_f3_hall_e")]
        for start, goal in pairs:
            for accessible in (False, True):
                a = find_route(self.db_graph, start, goal, accessible=accessible)
                b = find_route(self.json_graph, start, goal, accessible=accessible)
                self.assertEqual(a["distance"], b["distance"], f"{start}->{goal} acc={accessible}")

    def test_closed_node_is_avoided(self):
        with connect() as conn:
            conn.execute("UPDATE nodes SET is_active = false WHERE id = 'merion_f2_elev'")
        try:
            g = load_graph()
            r = find_route(g, "merion_f1_entrance", "merion_f3_hall_nw", accessible=True)
            self.assertFalse(r["found"])  # elevator shaft passes floor 2, so floor 3 is cut off
            r = find_route(g, "merion_f1_entrance", "merion_f3_hall_nw")
            self.assertTrue(r["found"])  # stairs still work
            self.assertNotIn("merion_f2_elev", [n["id"] for n in r["path"]])
        finally:
            with connect() as conn:
                conn.execute("UPDATE nodes SET is_active = true WHERE id = 'merion_f2_elev'")


if __name__ == "__main__":
    unittest.main()
