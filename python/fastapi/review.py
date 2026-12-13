"""Run after-response checks on a synthetic report without a listening server."""

import argparse
import asyncio

import httpx
from fastapi import FastAPI, Request
from paxarc import (
    ChatModel,
    Pipeline,
    Policy,
    ReviewInbox,
    Signal,
    SignalSchema,
    Stage,
    protect,
)


class Schedule:
    def analyze(self, signals, prompt):
        if "scheduled" not in signals:
            return "uncertain"
        return "normal" if signals["scheduled"] else "suspicious"


async def run(model=None, port=11434):
    app = FastAPI()
    inbox = ReviewInbox(flagged_only=False, max_pending=8)
    schema = SignalSchema((Signal("scheduled", "bool", ("local", "remote")),))
    guard = protect(
        app,
        Policy(mode="protect"),
        inbox=inbox,
        signal_schema=schema,
        signal_provider=lambda scope: {"scheduled": scope["state"]["scheduled"]},
    )

    @app.get("/report")
    async def report(request: Request):
        # In a real application, read this fact from your trusted job scheduler.
        request.state.scheduled = False
        return {"report": "Fictional weekly totals", "rows": 8}

    stages = [Stage("1", "schedule", Schedule())]
    if model:
        stages.append(
            Stage(
                "2",
                "ollama",
                ChatModel(f"http://127.0.0.1:{port}/api/chat", model, ollama=True),
                destination="remote",
                when="flagged",
                prompt="Review a report job. An unscheduled report deserves investigation.",
            )
        )
    pipeline = Pipeline(tuple(stages), timeout=10, max_calls=2)
    async with httpx.AsyncClient(
        transport=httpx.ASGITransport(app=app), base_url="http://example.test"
    ) as client:
        response = await client.get("/report")
    print("Response", response.status_code, "·", guard.events[-1].action)
    print("Queue", inbox.pending, "pending,", inbox.dropped, "dropped")
    # A real service would drain batches in a separate scheduled worker.
    [findings] = await inbox.drain(pipeline)
    for finding in findings:
        print(finding.source, finding.label)
    return response.status_code, findings


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--ollama",
        metavar="MODEL",
        help="Run a second opinion using a local Ollama model",
    )
    parser.add_argument("--port", type=int, default=11434)
    args = parser.parse_args()
    if not 1 <= args.port <= 65535:
        parser.error("Invalid port")
    _, findings = asyncio.run(run(args.ollama, args.port))
    if any(f.label == "unavailable" for f in findings):
        parser.error(
            "A reviewer could not respond. Check the local model name and port."
        )
