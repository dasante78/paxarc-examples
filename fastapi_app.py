"""Run with python -m uvicorn fastapi_app:app --port 8040 --no-access-log."""

import os

from fastapi import FastAPI

from paxarc import install_decoy

app = FastAPI()


@app.get("/health")
def health():
    return {"ok": True}


install_decoy(
    app,
    service="example-fastapi",
    path=os.environ["PAXARC_PATH"],
    timelines=True,
    changelog=True,
    ghost_paths=["/fixture-v1/archive", "/fixture-v1/report"],
    labyrinth=True,
    honeypots=True,
    notice_path=os.getenv("PAXARC_NOTICE_PATH"),
    webhook=os.getenv("PAXARC_WEBHOOK") or None,
)
