"""Vercel serverless entrypoint for GET /jobs."""
from jobfeed.feed import load
from jobfeed.server import DEFAULT_DATA_PATH, make_handler

_BaseHandler = make_handler(load(str(DEFAULT_DATA_PATH)))


class handler(_BaseHandler):
    """Serve /jobs regardless of whether Vercel passes /jobs or /api/jobs."""

    def do_GET(self):
        path_only, _, query = self.path.partition("?")
        if path_only.rstrip("/") == "/api/jobs":
            self.path = f"/jobs?{query}" if query else "/jobs"
        super().do_GET()
