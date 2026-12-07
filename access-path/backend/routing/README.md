# routing — AccessPath pathfinding

A* (and Dijkstra) over backend/data/processed/campus_graph.json.
Pure Python standard library, so there's nothing to pip install.

## Files
| File | What it does |
|---|---|
| routing/graph.py | Loads Sean's campus_graph.json. Handles blocking a hallway or elevator so routes avoid it. Holds the A* distance estimate, set up so routes stay shortest even across buildings and floors. |
| routing/pathfinder.py | find_route(): A* or Dijkstra. Has an accessible mode that never uses stairs, and builds the step-by-step directions. |
| routing/\_\_main\_\_.py | Lets you try routes from the terminal with python -m routing .... |
| routing/\_\_init\_\_.py | Lets other code import it with one line. |
| tests/test_routing.py | The 14 tests: a small made-up building plus Sean's real graph. |
| routing/README.md | This file: what each part does and how to run it. |
| data/processed/campus_graph.json | Sean's graph file: the default input (see "Where the graph comes from" below). |

## Features
- **Accessible mode** (accessible=True): never uses stairs or anything marked
  accessible: false. Floor changes go through elevators, lifts and ramps.
- **Blocking**: an edge or node can be marked as blocked, which works like
  infinite weight (elevator out of service, hallway closed).
  - Graph-wide, until unblocked: graph.block_edge(a, b), graph.block_node(id),
    graph.unblock_*, graph.clear_blocks()
  - For one request only: find_route(..., blocked_edges=[(a, b)], blocked_nodes=[id])
- Skips edges whose is_active is false (set by closing them in the database).
- Returns turn-by-turn directions for the frontend.

## Try it (from backend/)
```bash
python -m routing --list merion                       # find node ids
python -m routing merion_f1_entrance merion_f3_hall_nw
python -m routing merion_f1_entrance merion_f3_hall_nw --accessible
python -m routing merion_f1_entrance merion_f3_hall_nw --accessible --db   # graph from the database
python -m unittest discover -s tests -v               # run the tests
```

## Where the graph comes from
- **Default:** data/processed/campus_graph.json.
- **Another file:** `--graph PATH`, or set `ACCESSPATH_GRAPH=PATH`.
- **The database:** `--db`. Closed elevators and hallways are avoided; needs the
  database running (see [db/README](../db/README.md)). The API always uses the database.

## Notes on the A* heuristic
Each building's canvas_x/canvas_y is its own 0–1000 frame, so straight-line
distance between buildings means nothing. The heuristic is 0 across buildings.
Within a building it is scaled down so it never overestimates, because elevator
and stair edges have a fixed cost but their coordinates shift a bit between
floors. The tests check that A* and Dijkstra give identical distances on the
real graph.

## Known data limitations (graph, not code)
- Outdoor paths are a flat 180 for now. Real walking distances will make
  cross-building routes more realistic.
- Blocking one elevator stop (for example merion_f2_elev) also stops the
  elevator from passing that floor, because the shaft is modeled as a chain
  f0–f1–f2–f3.
