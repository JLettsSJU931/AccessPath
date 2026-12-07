"""Student hazard reporting, PostGIS spatial snapping, and node resolution."""

from __future__ import annotations

from .connection import connect

# Columns returned by every hazard query
HAZARD_COLUMNS = """
    id, building, floor, hazard_type, description,
    canvas_x, canvas_y, affected_node_id, status, created_at, resolved_at
"""

# Restrict specific hazard types to matching map features
HAZARD_NODE_TYPES: dict[str, tuple[str, ...]] = {
    "broken_elevator": ("elevator",),
    "blocked_entrance": ("entrance", "ramp"),
}


def report_hazard(
    building: str,
    floor: int,
    hazard_type: str,
    canvas_x: float,
    canvas_y: float,
    description: str | None = None,
    snap_radius: float = 150.0,
) -> dict:
    """Save a hazard report, snap it to the nearest graph node, and disable that node."""
    # Check if this hazard restricts which node types it can snap to
    allowed_types = HAZARD_NODE_TYPES.get(hazard_type)

    # Convert (x, y) click coordinates into a PostGIS 2D point
    click_point = "ST_SetSRID(ST_MakePoint(%s, %s), 0)"

    with connect() as conn:
        if allowed_types:
            # Find the nearest node of a matching type within snap_radius
            nearest = conn.execute(
                f"""SELECT id FROM nodes
                    WHERE building = %s
                      AND floor = %s
                      AND type::text = ANY(%s)
                      AND ST_DWithin(plan_geom, {click_point}, %s)
                    ORDER BY plan_geom <-> {click_point}
                    LIMIT 1""",
                (building, floor, list(allowed_types), canvas_x, canvas_y, snap_radius, canvas_x, canvas_y),
            ).fetchone()
        else:
            # Find the nearest node of any type within snap_radius
            nearest = conn.execute(
                f"""SELECT id FROM nodes
                    WHERE building = %s
                      AND floor = %s
                      AND ST_DWithin(plan_geom, {click_point}, %s)
                    ORDER BY plan_geom <-> {click_point}
                    LIMIT 1""",
                (building, floor, canvas_x, canvas_y, snap_radius, canvas_x, canvas_y),
            ).fetchone()

        # Grab the snapped node's ID (or None if nothing was within range)
        affected_node_id = nearest["id"] if nearest else None

        # Mark the snapped node inactive so routing avoids it
        if affected_node_id:
            conn.execute(
                "UPDATE nodes SET is_active = false WHERE id = %s",
                (affected_node_id,),
            )

        # Insert the hazard into the database and return the created row
        return conn.execute(
            f"""INSERT INTO hazards (
                    building, floor, hazard_type, description,
                    canvas_x, canvas_y, affected_node_id
                )
                VALUES (%s, %s, %s, %s, %s, %s, %s)
                RETURNING {HAZARD_COLUMNS}""",
            (building, floor, hazard_type, description, canvas_x, canvas_y, affected_node_id),
        ).fetchone()


def list_hazards(
    status: str | None = "active",
    building: str | None = None,
    floor: int | None = None,
) -> list[dict]:
    """Fetch hazard reports, optionally filtered by status, building, and floor."""
    # Collect SQL filter conditions and query parameters
    where, params = [], []

    # Filter by status (e.g. 'active' or 'resolved')
    if status is not None:
        where.append("status = %s")
        params.append(status)

    # Filter by building name
    if building is not None:
        where.append("building = %s")
        params.append(building)

    # Filter by floor number
    if floor is not None:
        where.append("floor = %s")
        params.append(floor)

    # Assemble the final SELECT query
    sql = f"SELECT {HAZARD_COLUMNS} FROM hazards"
    if where:
        sql += " WHERE " + " AND ".join(where)
    sql += " ORDER BY created_at DESC"

    # Run the query and return matching hazard rows
    with connect() as conn:
        return conn.execute(sql, params).fetchall()


def resolve_hazard(hazard_id: int) -> dict | None:
    """Close out an active hazard and re-enable its snapped node"""
    with connect() as conn:
        # Mark the hazard resolved and stamp resolved_at
        row = conn.execute(
            f"""UPDATE hazards
                SET status = 'resolved', resolved_at = CURRENT_TIMESTAMP
                WHERE id = %s AND status = 'active'
                RETURNING {HAZARD_COLUMNS}""",
            (hazard_id,),
        ).fetchone()

        # Stop if the hazard was not found or already resolved
        if row is None:
            return None

        # Check if this hazard snapped to a node
        node_id = row["affected_node_id"]
        if node_id:
            # Verify no other active hazards are still blocking this node
            still_blocked = conn.execute(
                "SELECT 1 FROM hazards WHERE affected_node_id = %s AND status = 'active' LIMIT 1",
                (node_id,),
            ).fetchone()

            # Re-enable the node if zero active hazards remain
            if not still_blocked:
                conn.execute(
                    "UPDATE nodes SET is_active = true WHERE id = %s",
                    (node_id,),
                )

        # Return the updated hazard row
        return row
    
    