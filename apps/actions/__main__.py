"""Run the support desk without opening a network port."""

import asyncio
from pathlib import Path
from tempfile import TemporaryDirectory

import httpx

from apps.actions.app import Desk
from apps.identity import Member


async def run(path):
    desk = Desk(path)
    owner = Member("cobalt", "alex", can_export=True)
    human = desk.sessions.issue(owner)
    agent = desk.sessions.issue(
        Member("cobalt", "alex", can_export=True, is_agent=True)
    )

    async with httpx.AsyncClient(
        transport=httpx.ASGITransport(app=desk.app), base_url="http://testserver"
    ) as client:
        assert (
            await client.get("/cases/amber/one-v1", headers=human)
        ).status_code == 403
        assert (
            await client.get("/cases/cobalt/one-v1", headers=human)
        ).status_code == 200
        assert (await client.post("/exports", headers=human)).status_code == 200
        assert (
            await client.get("/cases/cobalt/two-v1", headers=human)
        ).status_code == 429
        print(
            "Other workspace denied. One read and two exported records used the allowance."
        )

        # Approval comes from the owner, independently of the assistant.
        ticket = desk.approve_share(owner, "one-v1", "billing")
        approved = {**agent, "X-Approval": ticket}
        wrong = "/share?case=one-v1&team=sales"
        right = "/share?case=one-v1&team=billing"
        assert (await client.post(wrong, headers=approved)).status_code == 403
        assert (await client.post(right, headers=approved)).status_code == 200
        assert (await client.post(right, headers=approved)).status_code == 403
        assert len(desk.shared) == 1
        print("Only the approved internal team received the case, exactly once.")

        codes = [
            (await client.post("/draft", headers=human)).status_code for _ in range(3)
        ]
        assert codes == [200, 200, 429] and desk.model_calls == 2
        print("Two drafts fit after reconciliation. The third stopped before dispatch.")


if __name__ == "__main__":
    with TemporaryDirectory() as temp:
        asyncio.run(run(Path(temp) / "actions.sqlite"))
