"""Simulate two local workers and a restart using a temporary quota database."""

import asyncio
from pathlib import Path
from tempfile import TemporaryDirectory

import httpx
from paxarc import Defense

from apps.identity import Member, Sessions
from apps.tenants.app import make_worker


def client(app):
    return httpx.AsyncClient(
        transport=httpx.ASGITransport(app=app), base_url="http://testserver"
    )


async def run(path):
    sessions = Sessions()
    first = sessions.issue(Member("cobalt", "member-1", can_export=True))
    second = sessions.issue(Member("cobalt", "member-2", can_export=True))
    other = sessions.issue(Member("amber", "member-1", can_export=True))
    viewer = sessions.issue(Member("amber", "viewer"))
    store = Defense(path)
    store.set_limit("monthly.totals", 2, tenant="cobalt", expected_version=0)
    one, _ = make_worker(path, sessions)
    two, _ = make_worker(path, sessions)
    async with client(one) as a, client(two) as b:
        first_report = await a.get("/totals", headers=first)
        second_report = await b.get("/totals", headers=second)
        assert first_report.json() == second_report.json() == {"monthly_total": 41}
        print("Two users on separate workers shared the Cobalt allowance.")

    restarted, guard = make_worker(path, sessions)
    async with client(restarted) as c:
        blocked = await c.get("/totals", headers=first)
        assert blocked.status_code == 429 and guard.events[-1].reason == "tenant_limit"
        assert int(blocked.headers["retry-after"]) > 0
        assert (await c.get("/account", headers=first)).status_code == 200
        assert (await c.get("/totals", headers=other)).json() == {"monthly_total": 12}
        assert (await c.get("/totals", headers=viewer)).status_code == 403
        print(
            "Restart preserved the quota. Cobalt totals 429, account 200, Amber totals 200."
        )
        store.set_limit(
            "monthly.totals",
            5,
            tenant="cobalt",
            expected_version=store.status()["version"],
        )
        assert (await c.get("/totals", headers=second)).status_code == 200
        print("Operator raised the quota. The same worker returned 200.")


if __name__ == "__main__":
    with TemporaryDirectory() as temp:
        asyncio.run(run(Path(temp) / "teams.sqlite"))
