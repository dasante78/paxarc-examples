"""Try with python scripts/run.py fastapi."""

import os

from fastapi import FastAPI
from fastapi.responses import JSONResponse
from paxarc import Policy, protect

app = FastAPI(title="Paxarc report example")
policy = Policy(
    mode=os.getenv("PAXARC_MODE", "monitor"),
    limit=2,
    failures=1,
    window=60,
    sensitive=("/report", "/private", "/health"),
)


def record(event):
    print(f"{event.action} {event.reason} HTTP {event.status}", flush=True)


guard = protect(app, policy, sink=record)


@app.get("/report")
async def report():
    return {"report": "Fictional weekly totals", "rows": 8}


@app.get("/private")
async def private():
    # Simulate an unsigned request. Keep your app's authentication here.
    return JSONResponse({"message": "Sign in first"}, status_code=401)


@app.get("/health")
async def health():
    return {"ok": True}
