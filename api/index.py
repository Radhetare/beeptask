"""Vercel serverless entrypoint for GET /."""
from jobfeed.feed import load
from jobfeed.server import DEFAULT_DATA_PATH, make_handler

_BaseHandler = make_handler(load(str(DEFAULT_DATA_PATH)))


class handler(_BaseHandler):
    """Always route requests handled by this function to GET /."""

    def do_GET(self):
        _, _, query = self.path.partition("?")
        self.path = f"/?{query}" if query else "/"
        super().do_GET()
