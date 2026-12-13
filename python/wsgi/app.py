"""Try with python scripts/run.py wsgi."""

import json
import os

from paxarc import Policy, wrap_wsgi

policy = Policy(
    mode=os.getenv("PAXARC_MODE", "monitor"),
    limit=2,
    failures=1,
    window=60,
    sensitive=("/report", "/private", "/health"),
)


def record(event):
    print(f"{event.action} {event.reason} HTTP {event.status}", flush=True)


def application(environ, start_response):
    routes = {
        "/report": ("200 OK", {"report": "Fictional weekly totals", "rows": 8}),
        "/private": ("401 Unauthorized", {"message": "Sign in first"}),
        "/health": ("200 OK", {"ok": True}),
    }
    status, payload = routes.get(
        environ["PATH_INFO"], ("404 Not Found", {"message": "Unknown route"})
    )
    start_response(status, [("Content-Type", "application/json")])
    return [json.dumps(payload).encode()]


app = wrap_wsgi(application, policy, sink=record)
