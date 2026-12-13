"""HTTP-only app. Start with ASGI lifespan disabled."""

import json
import os

from paxarc import Policy, wrap_asgi

policy = Policy(
    mode=os.getenv("PAXARC_MODE", "monitor"),
    limit=2,
    failures=1,
    window=60,
    sensitive=("/report", "/private", "/health"),
)


def record(event):
    print(f"{event.action} {event.reason} HTTP {event.status}", flush=True)


async def application(scope, receive, send):
    if scope["type"] != "http":
        raise NotImplementedError("HTTP only")
    routes = {
        "/report": (200, {"report": "Fictional weekly totals", "rows": 8}),
        "/private": (401, {"message": "Sign in first"}),
        "/health": (200, {"ok": True}),
    }
    status, payload = routes.get(scope["path"], (404, {"message": "Unknown route"}))
    await send(
        {
            "type": "http.response.start",
            "status": status,
            "headers": [(b"content-type", b"application/json")],
        }
    )
    await send({"type": "http.response.body", "body": json.dumps(payload).encode()})


app = wrap_asgi(application, policy, sink=record)
