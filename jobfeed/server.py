"""Minimal HTTP server exposing GET /jobs backed by jobfeed.feed.search."""
import argparse
import json
import os
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlsplit

from jobfeed.feed import load, search

DEFAULT_DATA_PATH = Path(__file__).resolve().parent.parent / "data" / "jobs.json"
_TRUE_VALUES = frozenset({"true", "1", "yes"})
_FALSE_VALUES = frozenset({"false", "0", "no"})


def _parse_bool_param(raw):
    """Parse an optional boolean query parameter, raising ValueError if invalid."""
    if raw is None or raw == "":
        return True
    lowered = raw.strip().lower()
    if lowered in _TRUE_VALUES:
        return True
    if lowered in _FALSE_VALUES:
        return False
    raise ValueError(f"Invalid boolean value for fresher_only: {raw!r}")


def make_handler(jobs):
    """Create a request handler class bound to an in-memory jobs list."""

    class JobFeedHandler(BaseHTTPRequestHandler):
        """HTTP handler serving GET /jobs as JSON sorted newest first."""

        def _send_json(self, status, payload):
            body = json.dumps(payload).encode("utf-8")
            self.send_response(status)
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.send_header("Access-Control-Allow-Origin", "*")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

        def do_GET(self):
            parsed = urlsplit(self.path)
            if parsed.path == "/":
                self._send_json(
                    200,
                    {
                        "status": "ok",
                        "endpoint": "/jobs",
                        "example": "/jobs?city=Pune&q=analyst",
                    },
                )
                return
            if parsed.path.rstrip("/") != "/jobs":
                self._send_json(404, {"error": "Not found"})
                return

            params = parse_qs(parsed.query, keep_blank_values=True)
            city = params.get("city", [None])[0]
            q = params.get("q", [None])[0]
            try:
                fresher_only = _parse_bool_param(params.get("fresher_only", [None])[0])
            except ValueError as exc:
                self._send_json(400, {"error": str(exc)})
                return

            results = search(jobs, city=city, role_contains=q, fresher_only=fresher_only)
            self._send_json(200, results)

        def log_message(self, format, *args):
            # Silence default stderr access logs during tests unless overridden.
            return

    return JobFeedHandler


def create_server(host="127.0.0.1", port=8000, data_path=DEFAULT_DATA_PATH):
    """Instantiate a ThreadingHTTPServer serving the jobs dataset."""
    jobs = load(str(data_path))
    return ThreadingHTTPServer((host, port), make_handler(jobs))


def main():
    default_port = int(os.environ.get("PORT", "8000"))
    default_host = os.environ.get("HOST", "0.0.0.0" if "PORT" in os.environ else "127.0.0.1")

    parser = argparse.ArgumentParser(description="Run the jobfeed HTTP server.")
    parser.add_argument("--host", default=default_host, help=f"Bind host (default: {default_host})")
    parser.add_argument("--port", type=int, default=default_port, help=f"Bind port (default: {default_port})")
    parser.add_argument("--data", default=str(DEFAULT_DATA_PATH), help="Path to jobs JSON file")
    args = parser.parse_args()

    server = create_server(host=args.host, port=args.port, data_path=args.data)
    print(f"Serving GET /jobs on http://{args.host}:{args.port}")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()


if __name__ == "__main__":
    main()
