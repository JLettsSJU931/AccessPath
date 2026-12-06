"""Database commands (run from backend/ with the Docker database running):

    python -m db seed                          # load campus_graph.json into the database
    python -m db status                        # row counts and anything currently closed
    python -m db close merion_f2_elev          # close a node (elevator out of service)
    python -m db close merion_f1_hall_nw merion_f1_hall_ne   # close the edge between two nodes
    python -m db open merion_f2_elev           # reopen it (same arguments as close)
    python -m db route merion_f1_entrance merion_f3_hall_nw --accessible   # route using DB data
"""

import argparse
import sys

from .connection import connect, database_url


def set_active(ids: list[str], active: bool) -> None:
    with connect() as conn:
        if len(ids) == 1:
            n = conn.execute("UPDATE nodes SET is_active = %s WHERE id = %s",
                             (active, ids[0])).rowcount
            what = f"node {ids[0]}"
        else:
            a, b = ids
            n = conn.execute(
                """UPDATE edges SET is_active = %s
                   WHERE (source = %s AND target = %s) OR (source = %s AND target = %s)""",
                (active, a, b, b, a),
            ).rowcount
            what = f"edge {a} <-> {b}"
    if n == 0:
        sys.exit(f"Not found: {what}")
    print(f"{'Opened' if active else 'Closed'} {what}")


def status() -> None:
    with connect() as conn:
        print(f"Database: {database_url().rsplit('@', 1)[-1]}")
        for table in ("buildings", "floors", "nodes", "edges"):
            count = conn.execute(f"SELECT count(*) AS n FROM {table}").fetchone()["n"]
            print(f"  {table:10} {count}")
        closed = conn.execute("SELECT * FROM closures").fetchall()
        print("Closed:" if closed else "Nothing is closed.")
        for c in closed:
            print(f"  {c['kind']:5} {c['what']}  ({c['description']})")


def main(argv=None) -> int:
    p = argparse.ArgumentParser(prog="python -m db")
    sub = p.add_subparsers(dest="cmd", required=True)
    sub.add_parser("seed", help="load campus_graph.json into the database")
    sub.add_parser("status", help="row counts and closures")
    for name in ("close", "open"):
        sp = sub.add_parser(name, help=f"{name} a node (1 id) or an edge (2 ids)")
        sp.add_argument("ids", nargs="+", metavar="NODE_ID")
    rp = sub.add_parser("route", help="find a route using the database graph")
    rp.add_argument("start")
    rp.add_argument("goal")
    rp.add_argument("--accessible", action="store_true")
    args = p.parse_args(argv)

    if args.cmd == "seed":
        from .seed import GRAPH_PATH, seed
        n_nodes, n_edges = seed()
        print(f"Loaded {n_nodes} nodes and {n_edges} edges from {GRAPH_PATH.name}")
    elif args.cmd == "status":
        status()
    elif args.cmd in ("close", "open"):
        if len(args.ids) > 2:
            p.error("give 1 node id, or 2 node ids for an edge")
        set_active(args.ids, args.cmd == "open")
    elif args.cmd == "route":
        from routing import RouteError, find_route
        from .loader import load_graph
        try:
            r = find_route(load_graph(), args.start, args.goal, accessible=args.accessible)
        except RouteError as e:
            sys.exit(f"Error: {e}")
        if not r["found"]:
            print("No route found.")
            return 1
        for i, step in enumerate(r["directions"], 1):
            print(f"{i}. {step}")
        print(f"\nDistance: {r['distance']}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
