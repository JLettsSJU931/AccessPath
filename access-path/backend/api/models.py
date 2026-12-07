"""Shapes of the API's responses. FastAPI uses these to check what it sends
and to build the interactive docs at http://localhost:8000/docs."""

from __future__ import annotations

from datetime import datetime
from typing import Literal

from pydantic import BaseModel

NodeType = Literal["room", "hallway", "elevator", "stairs", "entrance", "ramp"]


class Floor(BaseModel):
    floor: int  # internal number used in node ids (f0, f1, ...)
    label: str  # what people call it ("Ground Floor", "Mezzanine")
    plan_url: str | None  # floor-plan image, e.g. /plans/merion_floor_1.png


class Building(BaseModel):
    name: str
    floors: list[Floor]


class Node(BaseModel):
    id: str
    building: str
    floor: int
    label: str
    type: NodeType
    accessible: bool  # false = stairwell (never used in accessible mode)
    is_active: bool = True  # false = closed
    canvas_x: float  # position on the floor plan: x/1000 of the image width
    canvas_y: float  # y/1000 of the image height


class Route(BaseModel):
    found: bool
    distance: float | None  # total cost; None when no route exists
    path: list[Node]  # every stop from start to goal, with positions for drawing
    edges: list[str]  # type of each hop between consecutive path nodes ("hallway", "elevator", ...)
    directions: list[str]  # human-readable steps
    direction_node_ids: list[str] = []
    nodes_expanded: int  # how much searching it took (A* vs Dijkstra comparison)


class Closure(BaseModel):
    kind: Literal["node", "edge"]
    what: str  # node id, or "a <-> b" for an edge
    description: str


class StatusChange(BaseModel):
    target: str  # what was changed: node id, or "a <-> b" for an edge
    is_active: bool


class GraphInfo(BaseModel):
    status: str
    nodes: int
    edges: int
    closures: int
    loaded_at: datetime  # when the API last read the graph from the database

class HazardCreate(BaseModel):
    building: str
    floor: int
    canvas_x: float  # x coordinate where the hazard was reported (0 to 1000)
    canvas_y: float  # y coordinate where the hazard was reported (0 to 1000)
    hazard_type: str  # e.g. "broken_elevator", "blocked_entrance", "blocked_hallway"
    description: str | None = None
    reported_by: str | None = None


class Hazard(BaseModel):
    id: int
    building: str
    floor: int
    canvas_x: float
    canvas_y: float
    hazard_type: str
    description: str | None = None
    status: str  # "active" or "resolved"
    affected_node_id: str | None = None  # nearest node automatically closed if applicable
    created_at: datetime
    resolved_at: datetime | None = None  # set when the hazard is cleared
