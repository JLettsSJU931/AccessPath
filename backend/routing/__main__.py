"""Try a route from the terminal (run from backend/):

    python -m routing merion_f1_entrance merion_f3_hall_nw
    python -m routing merion_f1_entrance merion_f3_hall_nw --accessible
    python -m routing merion_f1_entrance merion_f3_hall_nw --accessible --block merion_f1_elev
    python -m routing --list merion          # list node ids containing "merion"
    python -m routing merion_f1_entrance merion_f3_hall_nw --accessible --db   # use the database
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
    source = p.add_mutually_exclusive_group()  # load the graph from a file OR the database, not both
    source.add_argument("--graph", help="path to campus_graph.json")  # use a different graph file
    source.add_argument("--db", action="store_true",
                        help="load the graph from the PostGIS database (see db/README.md)")
    p.add_argument("--list", metavar="TEXT", help="list node ids containing TEXT")  # search mode
    args = p.parse_args(argv)  # read what the user typed

    if args.db:  # read nodes/edges from the database (closed elevators etc. are avoided)
        graph = _graph_from_db()
        if graph is None:  # couldn't connect; the error was already printed
            return 3  # exit code 3 = database problem
    else:
        graph = CampusGraph.from_json(args.graph)  # load the campus graph from the JSON file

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


def _graph_from_db():
    """Load the graph from the database, or print what's wrong and return None."""
    try:
        from db import database_url, load_graph  # only needed with --db, so imported here
    except ImportError:  # psycopg isn't installed
        print("Error: the database driver isn't installed. Run: pip install -r requirements.txt",
              file=sys.stderr)
        return None
    try:
        return load_graph()  # read nodes and edges from PostGIS
    except Exception as e:  # database not running, wrong port/password, or not seeded
        where = database_url().rsplit("@", 1)[-1]  # host:port/name, without the password
        print(f"Error: couldn't load the graph from the database at {where}.\n"
              f"  Is it running? (docker compose up -d)  Is it seeded? (python -m db seed)\n"
              f"  Details: {str(e).strip().splitlines()[0] if str(e).strip() else type(e).__name__}",
              file=sys.stderr)
        return None


if __name__ == "__main__":  # only runs when started from the terminal
    sys.exit(main())  # run main() and pass its exit code back
