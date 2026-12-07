# AccessPath

Accessible indoor navigation for four campus buildings: Merion, Mandeville,
Barbelin and Bellarmine. Ask for a route between two rooms and get step-by-step
directions; accessible mode never uses stairs, and routes avoid anything marked
closed (an elevator out of service, a hallway under construction).

Software Engineering course project.

## How it fits together
```
Floor-plan PDFs ──parse_blueprints.py──> room positions ──graph_builder.py──> campus_graph.json
                                                                                    │ python -m db seed
                                                                                    ▼
          Frontend (todo) ──HTTP──> FastAPI (api/) ──> routing/ (A*) <── PostGIS database (db/)
```

| Folder | What's in it | Docs |
|---|---|---|
| `backend/data/` | Floor-plan PDFs, the parser, and the generated graph and floor-plan images | below |
| `backend/routing/` | Pathfinding: A*/Dijkstra, accessible mode, directions | [routing/README](backend/routing/README.md) |
| `backend/db/` | PostgreSQL + PostGIS database (runs in Docker) | [db/README](backend/db/README.md) |
| `backend/api/` | FastAPI endpoints the frontend calls | [api/README](backend/api/README.md) |
| `backend/tests/` | Tests for routing, the database and the API | |
| `AStarAlgorithm/` | Early grid-based A* prototype (not used by the app) | |

## Setup (once)
You need **Docker Desktop** (running) and **Python 3.10+**. You don't need to install Postgres.

```bash
# from the repo root
docker compose up -d --build                    # start the database (first run downloads ~600 MB)

python3 -m venv ~/.venvs/accesspath             # Python environment
source ~/.venvs/accesspath/bin/activate         # Windows: %USERPROFILE%\.venvs\accesspath\Scripts\activate
pip install -r backend/requirements.txt

cd backend
python -m db seed                               # load the campus graph into the database
```

## Run it
```bash
docker compose up -d          # from the repo root, if the database isn't running
cd backend
python -m api                 # API at http://localhost:8000; try every endpoint at /docs
```

Run the tests from `backend/`: `python -m unittest discover -s tests -v`.
The database and API tests are skipped when the database isn't running.

## Regenerating the map (only when floor plans change)
Run from the **repo root**. The parser is macOS-only (it uses Apple's Vision text recognition):
```bash
pip install pymupdf pyobjc-framework-Vision
python backend/data/parse_blueprints.py         # PDFs -> <building>_nodes.json + floor-plan PNGs
python backend/data/graph_builder.py            # adds hallways/elevators/stairs -> campus_graph.json
cd backend && python -m db seed                 # copy the new graph into the database
```
Hallways, elevators, stairs and their connections are hand-placed in `graph_builder.py`.
