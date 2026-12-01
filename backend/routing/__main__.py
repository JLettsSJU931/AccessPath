"""Try a route from the terminal (run from backend/):

    python -m routing merion_f1_entrance merion_f3_hall_nw
    python -m routing merion_f1_entrance merion_f3_hall_nw --accessible
    python -m routing merion_f1_entrance merion_f3_hall_nw --accessible --block merion_f1_elev
    python -m routing --list merion          # list node ids containing "merion"
"""

import argparse  # reads the words typed after "python -m routing"
import sys  # exit codes and printing errors

from . import CampusGraph, RouteError, find_route  # the routing code


def main(argv=None) -> int:
    p = argparse.ArgumentParser(prog="python -m routing")  # sets up the command-line options
    p.add_argument("start", nargs="?")  # 1st word: start node id (optional so --list works alone)
    p.add_argument("goal", nargs="?")  # 2nd word: goal node id
    p.add_argument("--accessible", action="store_true", help="no stairs")  # turns on accessible mode
    p.add_argument("--dijkstra", action="store_true", help="use Dijkstra instead of A*")
    p.add_argument("--block", action="append", default=[], metavar="NODE_ID",
                   help="block a node for this route (repeatable)")  # can be given more than once
    p.add_argument("--graph", help="path to campus_graph.json")  # use a different graph file
    p.add_argument("--list", metavar="TEXT", help="list node ids containing TEXT")  # search mode
    args = p.parse_args(argv)  # read what the user typed

    graph = CampusGraph.from_json(args.graph)  # load the campus graph

    if args.list is not None:  # user wants to search node ids
        for nid, n in graph.nodes.items():  # every node
            if args.list.lower() in nid.lower() or args.list.lower() in n["label"].lower():  # match
                print(f"{nid:40} {n['label']}")  # print the id and its name
        return 0  # done, success

    if not args.start or not args.goal:  # need both a start and a goal
        p.error("give a start and goal node id (or use --list)")

    try:
        r = find_route(graph, args.start, args.goal, accessible=args.accessible,
                       algorithm="dijkstra" if args.dijkstra else "astar",
                       blocked_nodes=args.block)  # find the route
    except RouteError as e:  # bad node id or not usable in accessible mode
        print(f"Error: {e}", file=sys.stderr)
        return 2  # exit code 2 = bad input

    if not r["found"]:  # nothing connects the two places
        print("No route found.")
        return 1  # exit code 1 = no route
    for i, step in enumerate(r["directions"], 1):  # number the steps starting at 1
        print(f"{i}. {step}")
    print(f"\nDistance: {r['distance']}  |  nodes on path: {len(r['path'])}"
          f"  |  nodes expanded: {r['nodes_expanded']}")  # summary line
    return 0  # exit code 0 = success


if __name__ == "__main__":  # only runs when started from the terminal
    sys.exit(main())  # run main() and pass its exit code back
