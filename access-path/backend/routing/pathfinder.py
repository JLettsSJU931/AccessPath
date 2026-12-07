"""A* / Dijkstra over the campus graph.

Main entry point for the backend:

    from routing import CampusGraph, find_route
    graph = CampusGraph.from_json()          # load once at startup
    result = find_route(graph, "merion_f1_entrance", "merion_f3_hall_nw", accessible=True)
"""

from __future__ import annotations  # lets us write type hints like "str | None" on older Python

import heapq  # priority queue: always hands back the cheapest node next
import itertools  # itertools.count() gives 0, 1, 2, ... for breaking ties
import math  # math.inf means "infinitely far / not reachable"

from .graph import CampusGraph, _edge_key  # the graph class and the edge-pair helper


class RouteError(ValueError):
    """Bad request (unknown node, start/goal not usable in accessible mode, ...)."""


def find_route(
    graph: CampusGraph,  # the loaded campus graph
    start: str,  # node id to start from
    goal: str,  # node id to end at
    accessible: bool = False,  # True = no stairs
    algorithm: str = "astar",  # "astar" or "dijkstra"
    blocked_edges: list[tuple[str, str]] | None = None,  # edges to avoid for this route only
    blocked_nodes: list[str] | None = None,  # nodes to avoid for this route only
) -> dict:
    """Shortest route from start to goal.

    accessible=True  -> never uses stairs or any edge/node marked accessible: false,
                        so floor changes happen through elevators/lifts/ramps.
    algorithm        -> "astar" (default) or "dijkstra". Both give the same length.
    blocked_edges / blocked_nodes -> blocked only for this one request, on top of
                        whatever is blocked on the graph itself (graph.block_edge()).

    Returns a dict:
        found           bool
        distance        total cost (None if not found)
        path            list of node dicts in order (start ... goal)
        edges           list of edge types between consecutive path nodes
        directions      list of human-readable steps
        nodes_expanded  how many nodes the search popped (useful to compare A*/Dijkstra)
    """
    if algorithm not in ("astar", "dijkstra"):  # only two algorithms are supported
        raise RouteError("algorithm must be 'astar' or 'dijkstra'")
    for n in (start, goal):  # check the start and the goal
        if n not in graph.nodes:  # typo or unknown id
            raise RouteError(f"Unknown node id: {n}")
        if accessible and not graph.nodes[n].get("accessible", True):  # e.g. a stairwell
            raise RouteError(f"{n} is not accessible, so it can't be used in accessible mode")

    extra_edges = {_edge_key(a, b) for a, b in (blocked_edges or [])}  # this route's blocked edges
    extra_nodes = set(blocked_nodes or [])  # this route's blocked nodes
    use_h = algorithm == "astar"  # A* uses the distance estimate; Dijkstra doesn't

    def h(n: str) -> float:
        # Estimated distance left from node n to the goal (always 0 for Dijkstra)
        return graph.heuristic(n, goal) if use_h else 0.0

    g = {start: 0.0}  # best known distance from the start to each node
    parent: dict[str, str | None] = {start: None}  # how we got to each node (to rebuild the path)
    tie = itertools.count()  # keeps heap ordering stable when f values tie
    open_heap = [(h(start), next(tie), start)]  # nodes to visit: (priority, tie-breaker, node id)
    closed: set[str] = set()  # nodes already finished
    expanded = 0  # how many nodes we've visited

    while open_heap:  # keep going while there are nodes left to visit
        _, _, cur = heapq.heappop(open_heap)  # take the most promising node
        if cur in closed:  # already finished it through a shorter way
            continue
        closed.add(cur)  # mark it finished
        expanded += 1  # count it

        if cur == goal:  # reached the destination
            return _build_result(graph, parent, goal, g[goal], expanded)

        for nbr in graph.adj[cur]:  # look at every neighbor of the current node
            if nbr in closed:  # already finished
                continue
            w = graph.edge_weight(cur, nbr, accessible, extra_edges, extra_nodes)  # cost to step there
            if w == math.inf:  # blocked, stairs in accessible mode, or turned off
                continue
            new_g = g[cur] + w  # total distance if we go through cur
            if new_g < g.get(nbr, math.inf):  # shorter than any way we found before
                g[nbr] = new_g  # save the new best distance
                parent[nbr] = cur  # remember we came from cur
                heapq.heappush(open_heap, (new_g + h(nbr), next(tie), nbr))  # queue it to visit

    # Ran out of nodes without reaching the goal: no route exists
    return {
        "found": False,
        "distance": None,
        "path": [],
        "edges": [],
        "directions": [],
        "nodes_expanded": expanded,
    }


def _build_result(graph: CampusGraph, parent: dict, goal: str, dist: float, expanded: int) -> dict:
    ids = []  # node ids along the route
    cur = goal  # start at the goal...
    while cur is not None:  # ...and walk backwards to the start
        ids.append(cur)
        cur = parent[cur]  # step to the node we came from
    ids.reverse()  # flip it so it goes start -> goal

    # The type of each hop ("hallway", "elevator", ...) between consecutive nodes
    edge_types = [graph.adj[a][b]["edge_type"] for a, b in zip(ids, ids[1:])]
    return {
        "found": True,
        "distance": round(dist, 2),  # total distance, 2 decimal places
        "path": [graph.nodes[i] for i in ids],  # full node info for each stop
        "edges": edge_types,
        "directions": _directions(graph, ids, edge_types),  # human-readable steps
        "nodes_expanded": expanded,
    }


def _turn_phrase(n_prev: dict, n_curr: dict, n_next: dict) -> str | None:
    """Compute relative turn direction from 2D floor-plan vectors (screen Y points down)."""
    v1x = n_curr["canvas_x"] - n_prev["canvas_x"]
    v1y = n_curr["canvas_y"] - n_prev["canvas_y"]
    v2x = n_next["canvas_x"] - n_curr["canvas_x"]
    v2y = n_next["canvas_y"] - n_curr["canvas_y"]
    mag1 = math.hypot(v1x, v1y)
    mag2 = math.hypot(v2x, v2y)
    if mag1 < 1e-6 or mag2 < 1e-6:
        return None
    cross = v1x * v2y - v1y * v2x
    dot = v1x * v2x + v1y * v2y
    angle = math.degrees(math.atan2(cross, dot))
    if abs(angle) < 30:
        return None
    if 30 <= angle < 135:
        return "Turn right"
    if -135 < angle <= -30:
        return "Turn left"
    return "Turn around"


def _directions(graph: CampusGraph, ids: list[str], edge_types: list[str]) -> list[str]:
    """Turn the node list into detailed turn-by-turn accessible navigation steps."""
    if len(ids) == 1:
        return [f"You are already at {graph.nodes[ids[0]]['label']}."]

    start_node = graph.nodes[ids[0]]
    steps = [f"Start at {start_node['label']} ({start_node['building']}, Floor {start_node['floor']})."]
    i = 0

    while i < len(edge_types):
        et = edge_types[i]
        if et in ("elevator", "stairs"):
            j = i
            while j + 1 < len(edge_types) and edge_types[j + 1] == et:
                j += 1
            n_from, n_to = graph.nodes[ids[i]], graph.nodes[ids[j + 1]]
            if n_from["floor"] == n_to["floor"]:
                steps.append(f"Use the accessible lift at {n_to['label']}.")
            else:
                word = "elevator" if et == "elevator" else "stairs"
                way = "up" if n_to["floor"] > n_from["floor"] else "down"
                steps.append(f"Take the {word} {way} from Floor {n_from['floor']} to {n_to['label']} (Floor {n_to['floor']}).")
            i = j + 1
        elif et == "outdoor_path":
            n_to = graph.nodes[ids[i + 1]]
            dist = round(graph.adj[ids[i]][ids[i + 1]]["distance"])
            steps.append(f"Exit the building and follow the accessible outdoor path (~{dist} units) to {n_to['label']} ({n_to['building']}).")
            i += 1
        elif et == "ramp":
            n_to = graph.nodes[ids[i + 1]]
            dist = round(graph.adj[ids[i]][ids[i + 1]]["distance"])
            steps.append(f"Follow the accessible ramp (~{dist} units) to {n_to['label']}.")
            i += 1
        else:
            # Walk hallway segment by segment, breaking at significant turns or named landmarks
            seg_start = i
            seg_dist = 0.0
            passed_landmarks: list[str] = []
            j = i

            while j < len(edge_types) and edge_types[j] == "hallway":
                seg_dist += graph.adj[ids[j]][ids[j + 1]]["distance"]
                mid_node = graph.nodes[ids[j + 1]]
                is_last_hop = (j + 1 == len(ids) - 1) or (edge_types[j + 1] != "hallway")

                if not is_last_hop:
                    turn = _turn_phrase(
                        graph.nodes[ids[j]],
                        mid_node,
                        graph.nodes[ids[j + 2]],
                    )
                    if turn:
                        via = f" (passing {', '.join(passed_landmarks)})" if passed_landmarks else ""
                        steps.append(
                            f"Follow the corridor ~{round(seg_dist)} units{via} to {mid_node['label']}, then {turn.lower()}."
                        )
                        j += 1
                        seg_start = j
                        seg_dist = 0.0
                        passed_landmarks = []
                        continue
                    elif mid_node.get("type") not in ("junction", "hallway"):
                        passed_landmarks.append(mid_node["label"])

                j += 1

            if j > seg_start:
                dest_node = graph.nodes[ids[j]]
                via = f" (passing {', '.join(passed_landmarks)})" if passed_landmarks else ""
                if j == len(ids) - 1:
                    steps.append(
                        f"Continue down the hallway ~{round(seg_dist)} units{via} to {dest_node['label']}."
                    )
                else:
                    steps.append(
                        f"Walk along the corridor ~{round(seg_dist)} units{via} toward {dest_node['label']}."
                    )
            i = j

    goal_node = graph.nodes[ids[-1]]
    steps.append(f"Arrive at {goal_node['label']} ({goal_node['building']}, Floor {goal_node['floor']}).")
    return steps
