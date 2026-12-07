"""Load campus_graph.json into the database.

Safe to run again: it replaces the buildings, floors, nodes and edges with
whatever is in the JSON file (run it after Sean regenerates the graph).
Note that this also reopens anything that was closed with "python -m db close".
"""

from __future__ import annotations

import json
from pathlib import Path

from .connection import connect

PROCESSED_DIR = Path(__file__).resolve().parent.parent / "data" / "processed"
GRAPH_PATH = PROCESSED_DIR / "campus_graph.json"

# Names people use for floors whose internal number differs from the label
# (see the comments in data/graph_builder.py). Anything not listed is "Floor N".
FLOOR_LABELS = {
    ("Merion", 0): "Basement",
    ("Barbelin", 0): "Ground Floor",
    ("Barbelin", 1): "1st Floor",
    ("Barbelin", 2): "2nd Floor",
    ("Barbelin", 3): "Mezzanine",
    ("Barbelin", 4): "3rd Floor",
    ("Bellarmine", 0): "Ground Floor",
    ("Bellarmine", 1): "1st Floor",
}


def seed(graph_path: Path = GRAPH_PATH, url: str | None = None) -> tuple[int, int]:
    data = json.loads(Path(graph_path).read_text())
    nodes, edges = data["nodes"], data["edges"]

    buildings = sorted({n["building"] for n in nodes})
    floors = sorted({(n["building"], n["floor"]) for n in nodes})

    with connect(url) as conn, conn.transaction():
        # Start clean so removed nodes/edges don't linger. CASCADE clears floors/nodes/edges too.
        conn.execute("TRUNCATE buildings, floors, nodes, edges RESTART IDENTITY CASCADE")

        with conn.cursor() as cur:
            cur.executemany("INSERT INTO buildings (name) VALUES (%s)", [(b,) for b in buildings])

            floor_rows = []
            for b, f in floors:
                png = f"{b.lower()}_floor_{f}.png"
                floor_rows.append((b, f, FLOOR_LABELS.get((b, f), f"Floor {f}"),
                                   png if (PROCESSED_DIR / png).exists() else None))
            cur.executemany(
                "INSERT INTO floors (building, floor, label, plan_image) VALUES (%s, %s, %s, %s)",
                floor_rows,
            )

            cur.executemany(
                """INSERT INTO nodes (id, building, floor, label, type, accessible, canvas_x, canvas_y)
                   VALUES (%(id)s, %(building)s, %(floor)s, %(label)s, %(type)s,
                           %(accessible)s, %(canvas_x)s, %(canvas_y)s)""",
                nodes,
            )

            cur.executemany(
                """INSERT INTO edges (source, target, distance, edge_type, accessible, is_active)
                   VALUES (%s, %s, %s, %s, %s, %s)""",
                [(e["source"], e["target"], e["distance"], e["edge_type"],
                  e.get("accessible", True), e.get("is_active", True)) for e in edges],
            )

    return len(nodes), len(edges)
