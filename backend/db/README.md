# db — AccessPath database (PostgreSQL + PostGIS)

Stores the campus graph (buildings, floors, nodes, edges) so the backend can
load routes from a database, and so closures (an elevator out of service, a
hallway under construction) can be changed without regenerating JSON.

## How it fits together
```
PDF floor plans --parse_blueprints.py--> *_nodes.json --graph_builder.py--> campus_graph.json
                                                                                  |
                                                                       python -m db seed
                                                                                  v
                     frontend <-- API (todo) <-- routing.find_route <-- db.load_graph() <-- PostGIS
                                       (python -m routing ... --db does this from the terminal)
```

## One-time setup (from the repo root)
Requires Docker Desktop to be running.
```bash
docker compose up -d --build                 # starts PostGIS on localhost:5433 + Adminer on :8080
python3 -m venv .venv                        # Python environment for the project
source .venv/bin/activate
pip install -r backend/requirements.txt      # psycopg (the Postgres driver)
cd backend
python -m db seed                            # load campus_graph.json into the database
python -m db status                          # check: 4 buildings, 14 floors, 399 nodes, 406 edges
```
Port 5433 is used because this machine already has a local Postgres on 5432.
Change it with `POSTGRES_PORT` in a `.env` file (copy `.env.example`) and set
`DATABASE_URL` to match.

## Everyday commands (from backend/, venv active)
| Command | What it does |
|---|---|
| `python -m db seed` | Reload everything from campus_graph.json (run after the graph is regenerated). Reopens all closures. |
| `python -m db status` | Row counts and anything currently closed |
| `python -m db close merion_f2_elev` | Close a node (elevator out of service) |
| `python -m db close <node_a> <node_b>` | Close the edge between two nodes |
| `python -m db open ...` | Reopen (same arguments as close) |
| `python -m routing <start> <goal> [--accessible] --db` | Find a route using the database (closures are avoided) |
| `python -m unittest discover -s tests -v` | All tests; the DB tests skip if the database isn't running |

Browse the data at http://localhost:8080 (Adminer): System **PostgreSQL**,
Server **db**, Username / Password / Database **accesspath**.
Or open a SQL shell: `docker exec -it accesspath-db psql -U accesspath`.

## Using it from the backend / API
```python
from db import load_graph
from routing import find_route

graph = load_graph()   # reload after closures change (it's fast: ~400 nodes)
result = find_route(graph, "merion_f1_entrance", "barbelin_f4_hall_e", accessible=True)
```

## Tables
| Table | Key columns |
|---|---|
| `buildings` | `name`, `footprint` (optional real-world outline, lat/lon) |
| `floors` | `building`, `floor`, `label` ("Mezzanine"), `plan_image` (PNG name for the frontend) |
| `nodes` | same fields as campus_graph.json + `is_active`, `plan_geom` (PostGIS point on the floor plan, auto-filled), `location` (optional lat/lon) |
| `edges` | same fields as campus_graph.json; one row per undirected edge (enforced) |

Views: `edge_lines` (each same-floor edge as a PostGIS line, for drawing on the
plan) and `closures` (everything with `is_active = false`).

## Resetting
```bash
docker compose down        # stop; data is kept
docker compose down -v     # stop and delete all data
docker compose up -d --build && (cd backend && python -m db seed)   # fresh start
```
Changed `schema.sql`? It's baked into the image, so run `down -v` then `up -d --build`.

## Possible next steps
- Fill `nodes.location` for the 4 entrances (lat/lon) and compute outdoor edge
  distances with `ST_Distance`, replacing the flat 180 in graph_builder.py.
  (Units need to match the floor-plan distances, so pick a scale factor.)
- Add a `reports` table if users should be able to report a broken elevator from the app.
