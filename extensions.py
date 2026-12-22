"""In-process FastAPI example. Uses a synthetic record and a local alert inbox."""

from fastapi import FastAPI
from fastapi.testclient import TestClient

from paxarc import Extensions, install_decoy


def run(mode):
    inbox = []
    extensions = Extensions(service="orders", mode=mode)
    extensions.decoy(
        "ledger", {"title": "Audit ledger", "data": {"batch": "Sample 42"}}
    )
    extensions.detector(
        "ledger-read", lambda e: e["evidence"].get("resource") == "x-ledger"
    )
    extensions.detector(
        "review", lambda e: "on-hold" in e["evidence"].get("signals", [])
    )
    extensions.policy(
        "hold-export",
        lambda e: (
            e["evidence"]["operation"] == "orders.export" and "review" in e["matches"]
        ),
    )

    def notify(event):
        if event["matches"]:
            inbox.append(event)

    extensions.destination("inbox", notify)
    app = FastAPI()
    install_decoy(app, service="orders", path="/fixture", extensions=extensions)
    with TestClient(app) as client:
        link = client.get("/fixture").json()["links"]["x-ledger"]
        assert client.get(link).json()["data"]["batch"] == "Sample 42"

    # In an app, run this after normal authorization and any Session Guard veto.
    # The application determines review status from trusted state, never the link.
    def export(on_hold):
        if extensions.blocked("orders.export", ["on-hold"] if on_hold else []):
            return 403
        return 200  # Stand-in for the real export.

    assert export(False) == 200
    assert export(True) == (403 if mode == "enforce" else 200)
    assert extensions.flush()
    assert [e["matches"] for e in inbox] == [["ledger-read"], ["review"]]
    print(mode, inbox[0]["type"], inbox[1]["decision"])


if __name__ == "__main__":
    run("observe")
    run("enforce")
