# db — PostgreSQL + PostGIS database

Holds the campus graph so the API can serve it, and stores what's **closed**
(an elevator out of service, a hallway under construction) so routes avoid it.

`campus_graph.json` is the source of the map; the database is a copy of it plus
the open/closed state. Change the map in `data/graph_builder.py` and reseed;
change open/closed in the database.

Setup is in the [main README](../../README.md#setup-once). Commands below run from `backend/`.

## Commands
| Command | What it does |
|---|---|
| `python -m db seed` | Load `campus_graph.json` into the database. **Also reopens everything that was closed.** |
| `python -m db status` | Row counts (4 buildings, 14 floors, 399 nodes, 406 edges) and anything closed |
| `python -m db close merion_f2_elev` | Close a node |
| `python -m db close <node_a> <node_b>` | Close the edge between two nodes |
| `python -m db open ...` | Reopen (same arguments as `close`) |
| `python -m routing <start> <goal> --accessible --db` | Find a route using the database's graph |

If the API is running, it doesn't see changes made with these commands until
`POST /reload` (changes made through the API itself apply immediately).

## Files
| File | Purpose |
|---|---|
| `schema.sql` | Tables, indexes and views |
| `Dockerfile` | PostGIS image with `schema.sql` built in (it runs the first time the database is created) |
| `connection.py` | Database address (`DATABASE_URL`, default `localhost:5433`) and `connect()` |
| `seed.py` | Copies `campus_graph.json` into the tables |
| `loader.py` | `load_graph()`: builds the routing `CampusGraph` from the tables; closed nodes are blocked |
| `queries.py` | All the SQL used by the API and the commands |
| `__main__.py` | The `python -m db` commands |

## Tables and views
| Name | Contents |
|---|---|
| `buildings` | `name`, `footprint` (optional real-world outline, unused for now) |
| `floors` | `building`, `floor`, `label` (e.g. "Mezzanine"), `plan_image` |
| `nodes` | The graph's points plus `is_active` (false = closed), `plan_geom` (PostGIS point, filled automatically) and `location` (optional lat/lon, unused for now) |
| `edges` | The graph's connections plus `is_active`; one row per pair, in either direction |
| `edge_lines` (view) | Each same-floor edge as a PostGIS line; used by the API's GeoJSON endpoint |
| `closures` (view) | Everything with `is_active = false` |

Floor numbers are internal (Barbelin's are 0–4); use `floors.label` for display.

## Looking at the data
- **Adminer** (web UI): http://localhost:8080. System *PostgreSQL*, server `db`, user, password and database `accesspath`.
- **SQL shell:** `docker exec -it accesspath-db psql -U accesspath`

## Settings and resetting
- The database listens on port **5433**, so it won't clash with a local Postgres on 5432.
  To change the port or password, copy `.env.example` to `.env` in the repo root, edit it,
  and set `DATABASE_URL` to match, e.g. `export DATABASE_URL=postgresql://accesspath:accesspath@localhost:5433/accesspath`.
- `docker compose down` stops the database and keeps the data. `docker compose down -v` deletes the data too.
- After editing `schema.sql`, run `docker compose down -v`, then `docker compose up -d --build`, then `python -m db seed`.
- The PostGIS image is Intel (amd64) only; on Apple Silicon, Docker runs it through Rosetta.

## Possible next steps
- Fill `nodes.location` (lat/lon) for the four entrances and compute outdoor distances
  with `ST_Distance`, replacing the flat 180 in `graph_builder.py` (scale to match floor-plan units).
- A `reports` table, if users should be able to report a broken elevator from the app.
