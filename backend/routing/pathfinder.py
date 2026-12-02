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


def _directions(graph: CampusGraph, ids: list[str], edge_types: list[str]) -> list[str]:
    """Turn the node list into short steps. Hallway hops are merged together."""
    if len(ids) == 1:  # start and goal are the same place
        return [f"You are already at {graph.nodes[ids[0]]['label']}."]

    steps = [f"Start at {graph.nodes[ids[0]]['label']}."]  # first step
    i = 0  # which hop we're on
    while i < len(edge_types):  # go through every hop
        et = edge_types[i]  # this hop's type
        if et in ("elevator", "stairs"):
            # Merge consecutive floor changes of the same kind into one step.
            j = i
            while j + 1 < len(edge_types) and edge_types[j + 1] == et:  # next hop is the same kind
                j += 1
            n_from, n_to = graph.nodes[ids[i]], graph.nodes[ids[j + 1]]  # where it starts and ends
            if n_from["floor"] == n_to["floor"]:  # same floor (e.g. a platform lift)
                steps.append(f"Use the {n_to['label']}.")
            else:
                # Use the label, not the floor number: some buildings (Barbelin)
                # number floors 0-4 internally but label them differently.
                word = "elevator" if et == "elevator" else "stairs"
                way = "up" if n_to["floor"] > n_from["floor"] else "down"  # going up or down
                steps.append(f"Take the {word} {way} to {n_to['label']}.")
            i = j + 1  # skip past the merged hops
        elif et == "outdoor_path":  # walking between buildings
            n_to = graph.nodes[ids[i + 1]]
            steps.append(f"Go outside and follow the accessible path to {n_to['label']}.")
            i += 1
        elif et == "ramp":
            steps.append(f"Take the {graph.nodes[ids[i + 1]]['label']}.")
            i += 1
        else:
            # Collapse a run of hallway hops into "walk to <last node>".
            j = i
            while j + 1 < len(edge_types) and edge_types[j + 1] == "hallway":  # next hop is hallway too
                j += 1
            steps.append(f"Walk to {graph.nodes[ids[j + 1]]['label']}.")
            i = j + 1  # skip past the merged hops

    steps.append(f"Arrive at {graph.nodes[ids[-1]]['label']}.")  # last step
    # Drop a "Walk to X" that's immediately followed by "Arrive at X".
    if len(steps) >= 3 and steps[-2] == f"Walk to {graph.nodes[ids[-1]]['label']}.":
        steps.pop(-2)
    return steps
