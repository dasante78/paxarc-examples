"""Try with python scripts/run.py starlette."""

import os

from paxarc import Policy, protect
from starlette.applications import Starlette
from starlette.responses import JSONResponse
from starlette.routing import Route

policy = Policy(
    mode=os.getenv("PAXARC_MODE", "monitor"),
    limit=2,
    failures=1,
    window=60,
    sensitive=("/report", "/private", "/health"),
)


def record(event):
    print(f"{event.action} {event.reason} HTTP {event.status}", flush=True)


async def report(request):
    return JSONResponse({"report": "Fictional weekly totals", "rows": 8})


async def private(request):
    return JSONResponse({"message": "Sign in first"}, status_code=401)


async def health(request):
    return JSONResponse({"ok": True})


app = Starlette(
    routes=[
        Route("/report", report),
        Route("/private", private),
        Route("/health", health),
    ]
)
guard = protect(app, policy, sink=record)
