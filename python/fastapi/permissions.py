"""Exercise the same trusted permission decision in Preview and Enforce."""

import asyncio

import httpx
from fastapi import FastAPI, HTTPException, Request
from paxarc import Policy, wrap_asgi


async def run(mode):
    routes = FastAPI()
    visits = []

    @routes.get("/report")
    async def report(request: Request):
        visits.append(request.state.account)
        # The application enforces its own authorization in every mode.
        if not request.state.can_read:
            raise HTTPException(403)
        return {"report": "Fictional weekly totals", "rows": 8}

    guarded = wrap_asgi(
        routes,
        Policy(mode=mode),
        principal=lambda scope: scope["state"]["account"],
        denied=lambda scope: not scope["state"]["can_read"],
    )

    async def request_for(account, team):
        async def authenticated(scope, receive, send):
            # Synthetic server-side session and resource owner. Replace with verified state.
            scope["state"] = {"account": account, "can_read": team == "blue"}
            await guarded(scope, receive, send)

        async with httpx.AsyncClient(
            transport=httpx.ASGITransport(app=authenticated),
            base_url="http://example.test",
        ) as client:
            response = await client.get("/report")
        action = guarded.guard.events[-1].action
        print(mode, account, "HTTP", response.status_code, action)
        return response.status_code, action

    allowed = await request_for("member", "blue")
    denied = await request_for("visitor", "orange")
    print("Handler ran for", ", ".join(visits))
    return allowed, denied, visits


if __name__ == "__main__":
    for mode in ("monitor", "protect"):
        asyncio.run(run(mode))
