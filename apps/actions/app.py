"""Authorize and reserve each action before releasing data or calling a tool."""

from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import JSONResponse
from paxarc import (
    Action,
    ActionGate,
    Budget,
    Live,
    Policy,
    Signal,
    SignalSchema,
    protect,
)

from apps.identity import Sessions

# All cases are team-owned. The keys identify immutable snapshots.
CASES = {
    "cobalt": {
        "one-v1": "Missing invoice",
        "two-v1": "Late parcel",
        "three-v1": "Refund",
    },
    "amber": {"one-v1": "Update plan", "two-v1": "New address"},
}
TEAMS = {"cobalt": {"billing", "sales"}, "amber": {"returns"}}
BUDGETS = {
    "data": Budget(
        window=3600,
        actor={"records": 3, "unique": 2, "bytes": 180},
        tenant={"records": 4},
    ),
    "sharing": Budget(window=3600, actor={"requests": 3}, approval=True),
    "model": Budget(window=3600, actor={"tokens": 12}, tenant={"cost": 32}),
}


def share_action(member, case, team):
    # Only the authenticated assistant can execute a delegation. Only the
    # account owner can approve one, through a separate trusted channel.
    if (
        not member.can_export
        or case not in CASES.get(member.team, {})
        or team not in TEAMS.get(member.team, set())
    ):
        raise HTTPException(403)
    return Action(
        tenant=member.team,
        actor=member.account,
        delegate="assistant",
        group="sharing",
        operation="share",
        resource=case,
        destination=team,
    )


class Desk:
    def __init__(self, path, *, policy=None, reviewer=None, shadow=True):
        self.sessions = Sessions()
        self.gate = ActionGate(path, BUDGETS)
        self.shared = []
        self.model_calls = 0
        api = FastAPI()

        @api.get("/cases/{workspace}/{case}")
        def read(request: Request, workspace: str, case: str):
            member = request.state.member
            if workspace != member.team or case not in CASES.get(workspace, {}):
                raise HTTPException(403)
            return self.release(member, "read", [case])

        @api.post("/exports")
        def export(request: Request):
            member = request.state.member
            if not member.can_export or member.team not in CASES:
                raise HTTPException(403)
            return self.release(member, "export", ["one-v1", "two-v1"])

        @api.post("/share")
        def share(request: Request, case: str, team: str):
            member = request.state.member
            if not member.is_agent:
                raise HTTPException(403)
            action = share_action(member, case, team)
            tickets = request.headers.getlist("X-Approval")
            if len(tickets) != 1:
                raise HTTPException(403)
            self.reserve(action, ticket=tickets[0])
            # This list stands in for the actual handoff to an internal team.
            self.shared.append(action)
            return {"shared": True}

        @api.post("/draft")
        def draft(request: Request):
            member = request.state.member
            if member.is_agent or member.team not in CASES:
                raise HTTPException(403)
            action = Action(**member.target("draft"), group="model")
            # A fixed prompt and bounded output cost at most 8 tokens at
            # 2 fictional cost units per token. Reserve the upper bound first.
            receipt = self.reserve(action, usage={"tokens": 8, "cost": 16})
            try:
                text, tokens = self.generate()
            except TimeoutError as exc:
                # Unknown provider outcome. Do not refund or repeat the call.
                raise HTTPException(504, "Draft status unknown") from exc
            settled = self.gate.settle(
                receipt, usage={"tokens": tokens, "cost": tokens * 2}
            )
            if not settled:
                # In production alert accounting and reconcile independently.
                raise HTTPException(500, "Usage reconciliation required")
            return {"draft": text}

        # Sessions authenticate first. The middleware can reject bursts before
        # the handler checks permissions and meters the actual work.
        self.review = None
        if reviewer is not None:
            self.review = Live(
                reviewer,
                shadow=shadow,
                action="throttle",
                schema=SignalSchema(
                    (Signal("prior_records", "int"), Signal("scheduled", "bool"))
                ),
                values=self.export_context,
            )
        self.guard = protect(
            api,
            policy
            or Policy(mode="protect", sensitive=("/exports", "/share", "/draft")),
            live={"/exports": self.review} if self.review else None,
            principal=lambda scope: scope["state"]["member"].principal,
        )
        self.app = self.sessions.authenticate(api)

    def export_context(self, scope):
        member = scope["state"]["member"]
        action = Action(**member.target("export"), group="data")
        # A local reviewer can use the snapshot. The handler still reserves atomically.
        return {
            "prior_records": self.gate.usage(action)["actor"]["records"],
            "scheduled": member.scheduled,
        }

    def approve_share(self, owner, case, team):
        """Simulate explicit owner consent outside the agent's HTTP surface."""
        if owner.is_agent:
            raise HTTPException(403)
        return self.gate.approve(share_action(owner, case, team), ttl=60)

    def reserve(self, action, **options):
        # The application already checked ownership and permissions above.
        try:
            decision = self.gate.reserve(action, authorized=True, **options)
        except Exception as exc:
            # Never proceed with an unavailable gate. Alert an operator in
            # production, without including credentials or the ticket.
            raise HTTPException(503, "Reservation unavailable") from exc
        if not decision.allowed:
            raise HTTPException(decision.status)
        return decision.receipt

    def release(self, member, operation, cases):
        if member.is_agent:
            raise HTTPException(403)
        # Charge the exact serialized response, including the JSON envelope.
        response = JSONResponse(
            {"cases": [CASES[member.team][key] for key in cases]},
            headers={"Cache-Control": "no-store"},
        )
        self.reserve(
            Action(**member.target(operation), group="data"),
            usage={"records": len(cases), "bytes": len(response.body)},
            resources=cases,
        )
        return response

    def generate(self):
        self.model_calls += 1
        return "Thanks for contacting us.", 4
