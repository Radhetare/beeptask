"""Vercel serverless entrypoint for GET /jobs."""
from jobfeed.feed import load
from jobfeed.server import DEFAULT_DATA_PATH, make_handler

_BaseHandler = make_handler(load(str(DEFAULT_DATA_PATH)))


class handler(_BaseHandler):
    """Always route requests handled by this function to GET /jobs."""

    def do_GET(self):
        _, _, query = self.path.partition("?")
        self.path = f"/jobs?{query}" if query else "/jobs"
        super().do_GET()
