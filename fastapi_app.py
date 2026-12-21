"""Run with python -m uvicorn fastapi_app:app --port 8040 --no-access-log."""

import os

from fastapi import FastAPI, Request, Response

from paxarc import DecoyKey, PermissionMonitor, install_decoy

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
monitor = PermissionMonitor(
    service=service, actions=list(operations.values()), webhook=webhook
)


@app.post("/fixture-permissions/{name}", include_in_schema=False)
async def restricted(name: str):
    # Disposable fixture. In your app, use the authenticated account and workspace.
    action = operations.get(name)
    if not action:
        return Response(status_code=404)
    # The fixture's policy always denies these four actions.
    monitor.denied(workspace="fixture-team", account="fixture-account", action=action)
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
