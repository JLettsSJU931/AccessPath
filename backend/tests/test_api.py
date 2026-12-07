"""API tests. Run from backend/ with the Docker database up and seeded:

    python -m unittest tests.test_api -v

Skipped automatically if FastAPI isn't installed or the database isn't reachable.
"""

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

try:
    from fastapi.testclient import TestClient

    from api.main import app
    from db import connect
    with connect() as _c:
        _c.execute("SELECT 1 FROM nodes LIMIT 1")
    SKIP = None
except Exception as e:  # no fastapi/httpx/psycopg, DB not running, or schema missing
    SKIP = str(e).splitlines()[0] if str(e) else type(e).__name__


@unittest.skipIf(SKIP, f"API test setup not available: {SKIP}")
class ApiTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.client = TestClient(app)
        cls.client.__enter__()  # runs startup, which loads the graph

    @classmethod
    def tearDownClass(cls):
        cls.client.__exit__(None, None, None)

    def get(self, url, **params):
        return self.client.get(url, params=params)

    def test_health(self):
        r = self.get("/health").json()
        self.assertEqual(r["status"], "ok")
        self.assertGreater(r["nodes"], 0)

    def test_buildings_and_plan_images(self):
        bs = {b["name"]: b for b in self.get("/buildings").json()}
        self.assertEqual(set(bs), {"Barbelin", "Bellarmine", "Mandeville", "Merion"})
        mezz = [f for f in bs["Barbelin"]["floors"] if f["floor"] == 3][0]
        self.assertEqual(mezz["label"], "Mezzanine")
        img = self.client.get(mezz["plan_url"])
        self.assertEqual(img.status_code, 200)
        self.assertEqual(img.headers["content-type"], "image/png")

    def test_nodes_filters(self):
        rooms = self.get("/nodes", building="Merion", floor=1, type="room").json()
        self.assertTrue(rooms)
        self.assertTrue(all(n["building"] == "Merion" and n["floor"] == 1 and n["type"] == "room"
                            for n in rooms))
        self.assertTrue(self.get("/nodes", q="entrance").json())
        self.assertEqual(self.get("/nodes", type="spaceship").status_code, 422)

    def test_node_lookup(self):
        self.assertEqual(self.get("/nodes/merion_f1_entrance").json()["type"], "entrance")
        self.assertEqual(self.get("/nodes/nope").status_code, 404)

    def test_floor_edges_geojson(self):
        fc = self.get("/buildings/Merion/floors/1/edges").json()
        self.assertEqual(fc["type"], "FeatureCollection")
        self.assertTrue(fc["features"])
        self.assertEqual(fc["features"][0]["geometry"]["type"], "LineString")
        self.assertEqual(self.get("/buildings/Merion/floors/9/edges").status_code, 404)

    def test_route(self):
        r = self.get("/route", start="merion_f1_entrance", goal="barbelin_f4_hall_e",
                     accessible=True).json()
        self.assertTrue(r["found"])
        self.assertEqual(r["path"][0]["id"], "merion_f1_entrance")
        self.assertEqual(r["path"][-1]["id"], "barbelin_f4_hall_e")
        self.assertNotIn("stairs", r["edges"])
        self.assertTrue(r["directions"])

    def test_route_errors(self):
        self.assertEqual(self.get("/route", start="nope", goal="merion_f1_entrance").status_code, 400)
        self.assertEqual(self.get("/route", start="merion_f1_stairs_nw", goal="merion_f1_entrance",
                                  accessible=True).status_code, 400)  # stairwell in accessible mode
        self.assertEqual(self.get("/route", start="merion_f1_entrance", goal="merion_f3_hall_nw",
                                  avoid="typo").status_code, 400)
        self.assertEqual(self.get("/route", start="a").status_code, 422)  # goal missing

    def test_route_avoid_is_per_request(self):
        args = dict(start="merion_f1_entrance", goal="merion_f3_hall_nw", accessible=True)
        self.assertFalse(self.get("/route", avoid="merion_f2_elev", **args).json()["found"])
        self.assertTrue(self.get("/route", **args).json()["found"])  # not remembered

    def test_close_and_open_node(self):
        args = dict(start="merion_f1_entrance", goal="merion_f3_hall_nw", accessible=True)
        try:
            self.assertEqual(self.client.post("/nodes/merion_f2_elev/close").status_code, 200)
            self.assertFalse(self.get("/route", **args).json()["found"])
            self.assertIn("merion_f2_elev", [c["what"] for c in self.get("/closures").json()])
        finally:
            self.assertEqual(self.client.post("/nodes/merion_f2_elev/open").status_code, 200)
        self.assertTrue(self.get("/route", **args).json()["found"])
        self.assertEqual(self.client.post("/nodes/nope/close").status_code, 404)

    def test_close_and_open_edge(self):
        try:
            r = self.client.post("/edges/close", params={"a": "merion_f1_hall_ne", "b": "merion_f1_hall_nw"})
            self.assertEqual(r.status_code, 200)  # either order works
            closed = [set(c["what"].split(" <-> ")) for c in self.get("/closures").json()
                      if c["kind"] == "edge"]
            self.assertIn({"merion_f1_hall_ne", "merion_f1_hall_nw"}, closed)
        finally:
            self.client.post("/edges/open", params={"a": "merion_f1_hall_nw", "b": "merion_f1_hall_ne"})
        self.assertEqual(self.get("/closures").json(), [])
        self.assertEqual(self.client.post("/edges/close", params={"a": "merion_f1_entrance",
                                                                  "b": "barbelin_f4_hall_e"}).status_code, 404)


if __name__ == "__main__":
    unittest.main()
