"""Vercel serverless entrypoint for GET /."""
from jobfeed.feed import load
from jobfeed.server import DEFAULT_DATA_PATH, make_handler

_BaseHandler = make_handler(load(str(DEFAULT_DATA_PATH)))


class handler(_BaseHandler):
    """Serve the root endpoint regardless of Vercel's internal rewrite path."""

    def do_GET(self):
        if self.path.split("?", 1)[0] == "/api/index":
            query = self.path.split("?", 1)[1] if "?" in self.path else ""
            self.path = f"/?{query}" if query else "/"
        super().do_GET()
