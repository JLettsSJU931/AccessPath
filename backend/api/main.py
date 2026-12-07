"""AccessPath HTTP API (FastAPI).

Run from backend/ with the database up:
    python -m api                      # or: uvicorn api.main:app --reload
Then open http://localhost:8000/docs to try every endpoint in the browser.

How it works: at startup the campus graph is read from the database once and
kept in memory, so routes are fast (well under a millisecond). Closing or
opening something through this API updates the database and reloads the graph.
Changes made elsewhere (python -m db close, Adminer) need POST /reload.
"""

from __future__ import annotations

import threading
from contextlib import asynccontextmanager
from datetime import datetime, timezone
from typing import Literal

from fastapi import FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import RedirectResponse
from fastapi.staticfiles import StaticFiles

from db import database_url, load_graph, queries
from db.seed import PROCESSED_DIR
from routing import CampusGraph, RouteError, find_route

from .models import Building, Closure, GraphInfo, Node, NodeType, Route, StatusChange
from db import hazards as hazard_db
from .models import Hazard, HazardCreate


# ---------- the in-memory graph ----------

class GraphCache:
    """Holds the current CampusGraph. reload() builds a new one and swaps it in,
    so requests already running keep using the old one safely."""

    def __init__(self) -> None:
        self._graph: CampusGraph | None = None
        self._lock = threading.Lock()  # only one reload at a time
        self.loaded_at: datetime | None = None

    @property
    def graph(self) -> CampusGraph:
        if self._graph is None:
            raise HTTPException(503, "Graph not loaded yet")
        return self._graph

    def reload(self) -> CampusGraph:
        with self._lock:
            self._graph = load_graph()
            self.loaded_at = datetime.now(timezone.utc)
            return self._graph


cache = GraphCache()


@asynccontextmanager
async def lifespan(app: FastAPI):
    try:
        cache.reload()
    except Exception as e:  # DB not running / not seeded: fail with a readable message
        where = database_url().rsplit("@", 1)[-1]
        raise RuntimeError(
            f"Couldn't load the campus graph from the database at {where}. "
            "Start it with 'docker compose up -d' and seed it with 'python -m db seed'. "
            f"Details: {e}"
        ) from e
    yield


app = FastAPI(
    title="AccessPath API",
    description="Accessible indoor routing for the Merion, Mandeville, Barbelin and Bellarmine buildings.",
    version="0.1.0",
    lifespan=lifespan,
)

# Let a frontend running on any local port (React dev server, plain HTML file, ...) call the API.
# Fine for a local demo; restrict allow_origins if this is ever hosted.
app.add_middleware(CORSMiddleware, allow_origins=["*"], allow_methods=["*"], allow_headers=["*"])

# Floor-plan images: /plans/merion_floor_1.png
app.mount("/plans", StaticFiles(directory=PROCESSED_DIR), name="plans")


def _plan_url(image: str | None) -> str | None:
    return f"/plans/{image}" if image else None


# ---------- general ----------

@app.get("/", include_in_schema=False)
def root():
    return RedirectResponse("/docs")


@app.get("/health", response_model=GraphInfo, tags=["general"])
def health():
    """Is the API up, and what graph is it using?"""
    g = cache.graph
    return GraphInfo(
        status="ok",
        nodes=len(g.nodes),
        edges=sum(len(nbrs) for nbrs in g.adj.values()) // 2,
        closures=len(queries.list_closures()),
        loaded_at=cache.loaded_at,
    )


@app.post("/reload", response_model=GraphInfo, tags=["general"])
def reload_graph():
    """Re-read the graph from the database (after python -m db seed/close/open or edits in Adminer)."""
    cache.reload()
    return health()


# ---------- buildings, floors, nodes ----------

@app.get("/buildings", response_model=list[Building], tags=["map"])
def buildings():
    """Every building with its floors and floor-plan image URLs."""
    return [
        Building(name=b["name"], floors=[
            {"floor": f["floor"], "label": f["label"], "plan_url": _plan_url(f["plan_image"])}
            for f in b["floors"]
        ])
        for b in queries.list_buildings()
    ]


@app.get("/nodes", response_model=list[Node], tags=["map"])
def nodes(
    building: str | None = None,
    floor: int | None = None,
    type: NodeType | None = None,
    q: str | None = Query(None, description="Text to search for in the id or label, e.g. '210'"),
):
    """Points on the map, for start/destination pickers and drawing. All filters are optional."""
    return queries.list_nodes(building, floor, type, q)


@app.get("/nodes/{node_id}", response_model=Node, tags=["map"])
def node(node_id: str):
    n = queries.get_node(node_id)
    if n is None:
        raise HTTPException(404, f"Unknown node id: {node_id}")
    return n


@app.get("/buildings/{building}/floors/{floor}/edges", tags=["map"])
def floor_edges(building: str, floor: int):
    """The floor's walkable connections as GeoJSON lines (built by PostGIS), for drawing on the plan.

    Coordinates are floor-plan positions from 0 to 1000, not lat/lon.
    """
    if queries.get_floor(building, floor) is None:
        raise HTTPException(404, f"Unknown floor: {building} {floor}")
    return queries.floor_edges_geojson(building, floor)


# ---------- routing ----------

@app.get("/route", response_model=Route, tags=["routing"])
def route(
    start: str = Query(..., description="Start node id, e.g. merion_f1_entrance"),
    goal: str = Query(..., description="Destination node id, e.g. barbelin_f4_hall_e"),
    accessible: bool = Query(False, description="Never use stairs"),
    algorithm: Literal["astar", "dijkstra"] = "astar",
    avoid: list[str] = Query([], description="Node ids to avoid for this route only (repeatable)"),
):
    """Shortest route from start to goal. found=false means no route exists
    (for example, the only elevator is closed and accessible=true)."""
    g = cache.graph
    unknown = [n for n in avoid if n not in g.nodes]
    if unknown:
        raise HTTPException(400, f"Unknown node id(s) in avoid: {', '.join(unknown)}")
    try:
        return find_route(g, start, goal, accessible=accessible, algorithm=algorithm,
                          blocked_nodes=avoid)
    except RouteError as e:  # unknown start/goal, or a stairwell in accessible mode
        raise HTTPException(400, str(e)) from e


# ---------- closures (elevator out of service, hallway closed) ----------

@app.get("/closures", response_model=list[Closure], tags=["closures"])
def closures():
    """Everything currently closed."""
    return queries.list_closures()


def _set_node(node_id: str, active: bool) -> StatusChange:
    if not queries.set_node_active(node_id, active):
        raise HTTPException(404, f"Unknown node id: {node_id}")
    cache.reload()
    return StatusChange(target=node_id, is_active=active)


def _set_edge(a: str, b: str, active: bool) -> StatusChange:
    if not queries.set_edge_active(a, b, active):
        raise HTTPException(404, f"No edge between {a} and {b}")
    cache.reload()
    return StatusChange(target=f"{a} <-> {b}", is_active=active)


@app.post("/nodes/{node_id}/close", response_model=StatusChange, tags=["closures"])
def close_node(node_id: str):
    """Close a node, e.g. merion_f2_elev for an elevator out of service. Routes avoid it right away."""
    return _set_node(node_id, False)


@app.post("/nodes/{node_id}/open", response_model=StatusChange, tags=["closures"])
def open_node(node_id: str):
    return _set_node(node_id, True)


@app.post("/edges/close", response_model=StatusChange, tags=["closures"])
def close_edge(a: str, b: str):
    """Close the connection between two nodes (either order), e.g. a hallway under construction."""
    return _set_edge(a, b, False)


@app.post("/edges/open", response_model=StatusChange, tags=["closures"])
def open_edge(a: str, b: str):
    return _set_edge(a, b, True)

# ---------- live hazards ----------

@app.get("/hazards", response_model=list[Hazard], tags=["hazards"])
def get_hazards(
    status: Literal["active", "resolved"] | None = "active",
    building: str | None = None,
    floor: int | None = None,
):
    """List reported hazards (defaults to active hazards)."""
    return hazard_db.list_hazards(status=status, building=building, floor=floor)


@app.post("/hazards", response_model=Hazard, tags=["hazards"])
def create_hazard(payload: HazardCreate):
    """Report a hazard on a floor plan. Automatically snaps to and closes the nearest matching node."""
    if queries.get_floor(payload.building, payload.floor) is None:
        raise HTTPException(404, f"Unknown floor: {payload.building} {payload.floor}")
    created = hazard_db.report_hazard(
        building=payload.building,
        floor=payload.floor,
        hazard_type=payload.hazard_type,
        canvas_x=payload.canvas_x,
        canvas_y=payload.canvas_y,
        description=payload.description,
    )
    cache.reload()
    return created


@app.post("/hazards/{hazard_id}/resolve", response_model=Hazard, tags=["hazards"])
def resolve_hazard(hazard_id: int):
    """Mark an active hazard as resolved and re-open its snapped node."""
    resolved = hazard_db.resolve_hazard(hazard_id)
    if resolved is None:
        raise HTTPException(404, f"Active hazard not found: {hazard_id}")
    cache.reload()
    return resolved