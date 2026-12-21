"""Run with python -m uvicorn fastapi_app:app --port 8040 --no-access-log."""

import os

from fastapi import FastAPI, Request, Response

from paxarc import DecoyKey, install_decoy

app = FastAPI()
service = "example-fastapi"
webhook = os.getenv("PAXARC_WEBHOOK") or None
marker = DecoyKey(service=service, webhook=webhook)


@app.get("/health")
def health():
    return {"ok": True}


@app.get("/fixture-protected", include_in_schema=False)
async def denied(request: Request):
    # Local fixture rejects every key. Use your existing failure branch in an app.
    marker.observe_rejected(request.headers.get("x-api-key"))
    return Response("Access denied", status_code=401)


install_decoy(
    app,
    service=service,
    completion_alerts=True,
    decoy_files=True,
    file_probe_alerts=os.getenv("PAXARC_FILE_PROBE_ALERTS") == "1",
    decoy_key=marker,
    path=os.environ["PAXARC_PATH"],
    timelines=True,
    changelog=True,
    ghost_paths=["/fixture-v1/archive", "/fixture-v1/report"],
    labyrinth=True,
    honeypots=True,
    notice_path=os.getenv("PAXARC_NOTICE_PATH"),
    webhook=webhook,
)
