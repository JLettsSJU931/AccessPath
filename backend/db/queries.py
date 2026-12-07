"""Every SQL query the API and the db commands need, in one place.

Each function opens its own short connection, so they're safe to call from
FastAPI's worker threads.
"""

from __future__ import annotations

import json

from .connection import connect

NODE_COLUMNS = "id, building, floor, label, type::text AS type, accessible, is_active, canvas_x, canvas_y"


# ---------- reading ----------

def list_buildings() -> list[dict]:
    """Buildings with their floors: [{"name": ..., "floors": [{"floor", "label", "plan_image"}]}]."""
    with connect() as conn:
        rows = conn.execute(
            "SELECT building, floor, label, plan_image FROM floors ORDER BY building, floor"
        ).fetchall()
    buildings: dict[str, dict] = {}
    for r in rows:
        b = buildings.setdefault(r["building"], {"name": r["building"], "floors": []})
        b["floors"].append({"floor": r["floor"], "label": r["label"], "plan_image": r["plan_image"]})
    return list(buildings.values())


def get_floor(building: str, floor: int) -> dict | None:
    with connect() as conn:
        return conn.execute(
            "SELECT building, floor, label, plan_image FROM floors WHERE building = %s AND floor = %s",
            (building, floor),
        ).fetchone()


def list_nodes(building: str | None = None, floor: int | None = None,
               type: str | None = None, q: str | None = None) -> list[dict]:
    """Nodes, optionally filtered. q matches the id or label (case ignored)."""
    where, params = [], []
    if building is not None:
        where.append("building = %s")
        params.append(building)
    if floor is not None:
        where.append("floor = %s")
        params.append(floor)
    if type is not None:
        where.append("type::text = %s")
        params.append(type)
    if q:
        where.append("(id ILIKE %s OR label ILIKE %s)")
        params += [f"%{q}%", f"%{q}%"]
    sql = f"SELECT {NODE_COLUMNS} FROM nodes"
    if where:
        sql += " WHERE " + " AND ".join(where)
    sql += " ORDER BY building, floor, label"
    with connect() as conn:
        return conn.execute(sql, params).fetchall()


def get_node(node_id: str) -> dict | None:
    with connect() as conn:
        return conn.execute(f"SELECT {NODE_COLUMNS} FROM nodes WHERE id = %s", (node_id,)).fetchone()


def list_closures() -> list[dict]:
    """Everything with is_active = false (the closures view in schema.sql)."""
    with connect() as conn:
        return conn.execute("SELECT kind, what, description FROM closures ORDER BY kind, what").fetchall()


def floor_edges_geojson(building: str, floor: int) -> dict:
    """The floor's hallway/ramp edges as a GeoJSON FeatureCollection (PostGIS builds the lines).

    Coordinates are floor-plan positions (0-1000), not lat/lon: x/1000 of the image width,
    y/1000 of its height.
    """
    with connect() as conn:
        rows = conn.execute(
            """SELECT id, source, target, edge_type::text AS edge_type, accessible, is_active,
                      ST_AsGeoJSON(geom) AS geometry
               FROM edge_lines WHERE building = %s AND floor = %s ORDER BY id""",
            (building, floor),
        ).fetchall()
    return {
        "type": "FeatureCollection",
        "features": [
            {
                "type": "Feature",
                "id": r["id"],
                "geometry": json.loads(r["geometry"]),
                "properties": {k: r[k] for k in ("source", "target", "edge_type", "accessible", "is_active")},
            }
            for r in rows
        ],
    }


# ---------- changing ----------

def set_node_active(node_id: str, active: bool) -> bool:
    """Open (True) or close (False) a node. Returns False if the node doesn't exist."""
    with connect() as conn:
        return conn.execute("UPDATE nodes SET is_active = %s WHERE id = %s",
                            (active, node_id)).rowcount > 0


def set_edge_active(a: str, b: str, active: bool) -> bool:
    """Open or close the edge between a and b (either order). Returns False if there's no such edge."""
    with connect() as conn:
        return conn.execute(
            """UPDATE edges SET is_active = %s
               WHERE (source = %s AND target = %s) OR (source = %s AND target = %s)""",
            (active, a, b, b, a),
        ).rowcount > 0
