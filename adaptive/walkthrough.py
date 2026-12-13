"""A reversible response to a fictional export. Run in process with no listener."""

from collections import deque
import asyncio
from pathlib import Path
from tempfile import TemporaryDirectory

from fastapi import FastAPI
from fastapi.testclient import TestClient
from paxarc import Defense, Pipeline, Policy, Signal, SignalSchema, Stage, protect
from paxarc.providers import ScoredModel


def sample_app(store, actor, pending):
    app = FastAPI()

    # These are fixed server-side fixtures. Real deployments must use verified
    # membership and an independent permission check before serving any data.
    def scope(request):
        if request["path"] == "/export":
            return {"tenant": "sample-team", "actor": actor, "operation": "export"}
        return None

    protect(
        app,
        Policy(mode="protect"),
        defense=store,
        scope=scope,
        principal=lambda request: actor,
        on_defense_event=lambda key, event: pending.append((key, event)),
    )

    @app.get("/export")
    def export():
        return {"report": "fictional"}

    @app.get("/health")
    def health():
        return {"ok": True}

    return app


def walkthrough(directory):
    path = Path(directory) / "demo.sqlite"
    store = Defense(path, mode="approval", threshold=10, ttl=120)
    queue = deque(maxlen=10)

    # A stand-in for a classifier, not a trained model or a security policy.
    def sample_score(signals):
        return 0.95 if signals["unscheduled"] else 0.1

    pipeline = Pipeline((Stage("1", "example", ScoredModel(sample_score)),))
    schema = SignalSchema((Signal("unscheduled", "bool", ("local",)),))
    with (
        TestClient(sample_app(store, "alice", queue)) as alice,
        TestClient(sample_app(Defense(path, create=False), "bob", queue)) as bob,
    ):
        assert alice.get("/export").status_code == 200
        event_id, event = queue.popleft()
        print("1. The app served the first report. The original response is final.")
        findings = asyncio.run(
            pipeline.run(event, schema=schema, values={"unscheduled": True})
        )
        assert [item.label for item in findings] == ["normal", "suspicious"]
        incident = store.recommend(event_id, findings)
        assert incident["state"] == "pending"
        print(
            "2. A local review flagged the unscheduled report. A decision is pending."
        )
        number = incident["id"]
        preview = store.preview(number)
        assert preview["successful"] == 1
        print("3. The proposed hold would have affected one earlier successful export.")
        # This example simulates a human operator choosing Approve.
        # Never call approve automatically based on an untrusted model response.
        store.approve(number, expected_version=preview["current_version"])
        blocked = alice.get("/export")
        assert blocked.status_code == 429 and int(blocked.headers["retry-after"]) > 0
        assert bob.get("/export").status_code == 200
        assert alice.get("/health").status_code == 200
        print(
            "4. Approved. Alice's export returned 429. Bob's export and health returned 200."
        )
        store.rollback(number, expected_version=store.status()["version"])
        assert alice.get("/export").status_code == 200
        print("5. Rolled back. Alice's export returned 200.")


if __name__ == "__main__":
    with TemporaryDirectory() as directory:
        walkthrough(directory)
