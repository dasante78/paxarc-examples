"""Run with python -m uvicorn fastapi_app:app --port 8040 --no-access-log."""

import os

from fastapi import FastAPI

from paxarc import protect

app = FastAPI()
protect(app, repo="example/fastapi", webhook=os.getenv("PAXARC_WEBHOOK"))


@app.get("/health")
def health():
    return {"ok": True}
