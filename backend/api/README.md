# api — FastAPI endpoints

What the frontend talks to. At startup it loads the campus graph from the
database and keeps it in memory, so a route takes well under a millisecond.

Setup is in the [main README](../../README.md#setup-once). Start it from `backend/`:
```bash
python -m api                 # http://localhost:8000 (restarts when code changes)
```
**http://localhost:8000/docs** lists every endpoint and lets you try each one in the browser.

## Endpoints
| Endpoint | Returns |
|---|---|
| `GET /health` | Status, node/edge counts, number of closures, when the graph was loaded |
| `GET /buildings` | Each building's floors: `floor`, `label`, `plan_url` |
| `GET /plans/<file>.png` | Floor-plan image (use `plan_url` from `/buildings`) |
| `GET /nodes?building=&floor=&type=&q=` | Points on the map. All filters optional; `type` is room, hallway, elevator, stairs, entrance or ramp; `q` searches ids and labels |
| `GET /nodes/{id}` | One node |
| `GET /buildings/{building}/floors/{floor}/edges` | The floor's connections as GeoJSON lines |
| `GET /route?start=&goal=&accessible=&algorithm=&avoid=` | A route (below). `avoid` repeats (`&avoid=a&avoid=b`) and applies to this request only |
| `GET /closures` | Everything currently closed |
| `POST /nodes/{id}/close`, `/nodes/{id}/open` | Close or reopen a node. Saved in the database; routes change immediately |
| `POST /edges/close?a=&b=`, `/edges/open?a=&b=` | Same for the edge between two nodes |
| `POST /reload` | Re-read the graph after changes made outside the API (`python -m db ...`, Adminer, reseeding) |

## Route response
```json
{
  "found": true,
  "distance": 625.0,
  "path": [{"id": "merion_f1_entrance", "building": "Merion", "floor": 1,
            "label": "Merion Main Accessible Entrance", "type": "entrance",
            "accessible": true, "is_active": true, "canvas_x": 420.0, "canvas_y": 450.0}, "..."],
  "edges": ["outdoor_path", "hallway", "elevator", "..."],
  "directions": ["Start at Merion Main Accessible Entrance.", "..."],
  "nodes_expanded": 61
}
```
| Status | Meaning |
|---|---|
| 200, `found: false` | No route exists (e.g. the only elevator is closed and `accessible=true`) |
| 400 | Unknown start, goal or `avoid` id, or a stairwell as start/goal in accessible mode |
| 404 | Unknown node, edge or floor (other endpoints) |
| 422 | A parameter is missing or the wrong type |

## Drawing on the floor plans
Positions (`canvas_x`, `canvas_y` and the GeoJSON coordinates) run from 0 to 1000 across
each floor's image: `left = canvas_x / 1000 × width`, `top = canvas_y / 1000 × height`.
Each building has its own frame, so don't compare positions across buildings.
To draw a route, group `path` by `building` and `floor` and draw each group on that floor's image.

## Notes
- CORS allows any origin, so a frontend on any local port can call the API. Restrict `allow_origins` in `main.py` if it's ever hosted.
- There's no login: anyone who can reach the API can close or open things. That's fine on localhost.
- Tests: `python -m unittest tests.test_api -v` (skipped if the database isn't running).
