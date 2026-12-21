"""Run with python -m uvicorn fastapi_app:app --port 8040 --no-access-log."""

import os

from fastapi import Depends, FastAPI, Request, Response
from starlette.background import BackgroundTask

from paxarc import DecoyKey, SessionGuard, VolumeMonitor, install_decoy

app = FastAPI()
service = "example-fastapi"
webhook = os.getenv("PAXARC_WEBHOOK") or None
marker = DecoyKey(service=service, webhook=webhook)
operations = {
    "billing": "billing.edit",
    "export": "data.export",
    "keys": "keys.create",
    "roles": "roles.edit",
}
# This disposable local app represents exactly one simulated verified session.
# In production read an opaque, non-secret label from trusted auth middleware.
volume = VolumeMonitor(service=service, count_limit=2, webhook=webhook)
guard = SessionGuard(
    service=service,
    actions=list(operations.values()),
    webhook=webhook,
    mode=os.getenv("PAXARC_FIXTURE_MODE", "observe"),
    identify=lambda _: {
        "workspace": "fixture-team",
        "account": "fixture-account",
        "client": "fixture-client",
    },
)


@app.get(
    "/fixture-report", dependencies=[Depends(guard.protect)], include_in_schema=False
)
async def report():
    data = b"Fixture report"
    return Response(
        data,
        background=BackgroundTask(
            volume.completed,
            workspace="fixture-team",
            account="fixture-account",
            bytes_sent=len(data),
        ),
    )


@app.post("/fixture-permissions/{name}", include_in_schema=False)
async def restricted(name: str, request: Request):
    # Disposable fixture. In your app, use the authenticated account and workspace.
    action = operations.get(name)
    if not action:
        return Response(status_code=404)
    # The fixture's policy always denies these four actions.
    guard.denied(request, action)
    return Response("Access denied", status_code=403)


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
    contain=True,
    guard=guard,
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
