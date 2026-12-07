"""Start the API (run from backend/):

    python -m api                 # http://localhost:8000, reloads when code changes
    python -m api --port 9000     # a different port
"""

import argparse

import uvicorn


def main() -> None:
    p = argparse.ArgumentParser(prog="python -m api")
    p.add_argument("--host", default="127.0.0.1", help="use 0.0.0.0 to allow other devices on your network")
    p.add_argument("--port", type=int, default=8000)
    p.add_argument("--no-reload", action="store_true", help="don't restart when code changes")
    args = p.parse_args()
    uvicorn.run("api.main:app", host=args.host, port=args.port, reload=not args.no_reload)


if __name__ == "__main__":
    main()
