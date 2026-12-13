"""Protect one tenant's private documents and its delegated export service."""

from queue import Queue

from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import JSONResponse
from paxarc import Policy, Signal, SignalSchema, wrap_asgi

from apps.identity import Sessions
from python.reviewers.ensemble import make_pipeline

DOCUMENTS = {
    "cobalt": tuple(f"Design note {i}" for i in range(64)),
    "amber": ("Service update", "Office calendar"),
}

# The lesson explicitly allows these two aggregates into local event logs and
# the in-process classifier. The database stores neither value.
REPORT_FIELDS = SignalSchema(
    (
        Signal("record_count", "int", ("local", "log")),
        Signal("scheduled", "bool", ("local", "log")),
    )
)


def export_allowed(member):
    return member.team in DOCUMENTS and member.can_export


def batch(member):
    return DOCUMENTS[member.team][: member.batch_size]


def export_request(scope):
    return scope["path"] == "/exports" and scope["method"] == "POST"


def target(scope):
    member = scope["state"]["member"]
    if export_request(scope) and export_allowed(member):
        return member.target("documents.export")


def facts(scope):
    if not target(scope):
        return {}
    member = scope["state"]["member"]
    return {
        "record_count": len(batch(member)),
        "scheduled": member.scheduled,
    }


class Library:
    def __init__(self, store, *, policy=None, live=None):
        self.sessions = Sessions()
        self.store = store
        self.pending = Queue(maxsize=16)
        self.exports_served = 0
        self.reviewer = make_pipeline()
        api = FastAPI()

        @api.get("/documents/{team}/{index}")
        def document(request: Request, team: str, index: int):
            member = request.state.member
            # Delegated export jobs cannot use the personal document viewer.
            if team != member.team or member.is_agent:
                raise HTTPException(403)
            if team not in DOCUMENTS or not 0 <= index < len(DOCUMENTS[team]):
                raise HTTPException(404)
            return JSONResponse(
                {"title": DOCUMENTS[team][index]}, headers={"Cache-Control": "no-store"}
            )

        @api.post("/exports")
        def export(request: Request):
            member = request.state.member
            if not export_allowed(member):
                raise HTTPException(403)
            self.exports_served += 1
            return JSONResponse(
                {"titles": batch(member)}, headers={"Cache-Control": "no-store"}
            )

        guarded = wrap_asgi(
            api,
            policy or Policy(mode="protect", sensitive=("/exports",)),
            principal=lambda scope: scope["state"]["member"].principal,
            denied=lambda scope: (
                export_request(scope) and not export_allowed(scope["state"]["member"])
            ),
            defense=store,
            scope=target,
            signal_schema=REPORT_FIELDS,
            signal_provider=facts,
            on_defense_event=self.after,
            **({"live": live} if live else {}),
        )
        self.guard = guarded.guard
        self.app = self.sessions.authenticate(guarded)

    def after(self, event_id, event):
        if event.status == 200:
            self.pending.put_nowait((event_id, event))

    async def review_one(self):
        # The demo drains one successful export at a time outside the handler.
        event_id, event = self.pending.get_nowait()
        findings = await self.reviewer.run(
            event, schema=REPORT_FIELDS, values=event.signals
        )
        labels = {finding.source: finding.label for finding in findings}
        # A large scheduled batch can be legitimate. Escalate only when
        # both reviewers agree. A human must still verify the evidence.
        incident = None
        if labels.get("report_size") == labels.get("scheduler") == "suspicious":
            incident = self.store.recommend(event_id, findings)
        return labels, incident
