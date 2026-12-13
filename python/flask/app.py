"""Try with python scripts/run.py flask."""

import os

from flask import Flask
from paxarc import Policy, install_flask

app = Flask(__name__)
policy = Policy(
    mode=os.getenv("PAXARC_MODE", "monitor"),
    limit=2,
    failures=1,
    window=60,
    sensitive=("/report", "/private", "/health"),
)


def record(event):
    print(f"{event.action} {event.reason} HTTP {event.status}", flush=True)


guard = install_flask(app, policy, sink=record)


@app.get("/report")
def report():
    return {"report": "Fictional weekly totals", "rows": 8}


@app.get("/private")
def private():
    return {"message": "Sign in first"}, 401


@app.get("/health")
def health():
    return {"ok": True}
