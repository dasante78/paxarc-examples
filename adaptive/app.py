"""Single fictional account and endpoint for the CLI tutorial. Loopback only."""

from fastapi import FastAPI
from paxarc import protect
from paxarc.settings import guard_options

app = FastAPI()


def scope(request):
    if request["path"] == "/export":
        return {"tenant": "example", "actor": "demo-account", "operation": "export"}
    return None


guard = protect(app, **guard_options(scope, sensitive=("/export",)))


@app.get("/export")
def export():
    return {"report": "fictional"}


@app.get("/health")
def health():
    return {"ok": True}
