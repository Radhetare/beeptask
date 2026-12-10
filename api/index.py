"""Vercel WSGI entrypoint routing / and /jobs via jobfeed.server.dispatch_request."""
from http import HTTPStatus
import json

from jobfeed.feed import load
from jobfeed.server import DEFAULT_DATA_PATH, dispatch_request

_JOBS = load(str(DEFAULT_DATA_PATH))


def app(environ, start_response):
    """PEP 3333 WSGI application for Vercel Python deployments."""
    method = environ.get("REQUEST_METHOD", "GET").upper()
    if method != "GET":
        status, payload = 405, {"error": "Method not allowed"}
    else:
        path = environ.get("PATH_INFO", "/")
        query = environ.get("QUERY_STRING", "")
        status, payload = dispatch_request(path, query, _JOBS)

    body = json.dumps(payload).encode("utf-8")
    reason = HTTPStatus(status).phrase
    headers = [
        ("Content-Type", "application/json; charset=utf-8"),
        ("Access-Control-Allow-Origin", "*"),
        ("Content-Length", str(len(body))),
    ]
    start_response(f"{status} {reason}", headers)
    return [body]


application = app
