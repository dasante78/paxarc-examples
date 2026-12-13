import asyncio

import httpx
import pytest

from python.proxy.app import FIXTURES, gateway


@pytest.mark.parametrize("mode", ["monitor", "protect"])
def test_gateway(mode):
    async def run():
        with gateway(mode) as (app, guard, calls):
            async with httpx.AsyncClient(
                transport=httpx.ASGITransport(app=app), base_url="http://example.test"
            ) as client:
                for _ in range(2):
                    response = await client.get(
                        "/report", headers={"X-Fictional": "example"}
                    )
                    assert (response.status_code, response.content) == FIXTURES[
                        "/report"
                    ]
                    assert "x-fictional" not in {k.lower() for k in calls[-1][1]}
                response = await client.get("/report")
                if mode == "protect":
                    assert response.status_code == 429
                    assert len(calls) == 2
                    assert int(response.headers["retry-after"]) > 0
                else:
                    assert response.status_code == 200 and len(calls) == 3
                assert guard.events[2].reason == "rate_limit"
                response = await client.get("/private")
                assert (response.status_code, response.content) == FIXTURES["/private"]
                assert (await client.get("/health")).status_code == 200

    asyncio.run(run())


def test_gateway_only_forwards_known_bodyless_gets():
    async def run():
        with gateway() as (app, _, calls):
            async with httpx.AsyncClient(
                transport=httpx.ASGITransport(app=app), base_url="http://example.test"
            ) as client:
                assert (await client.get("/report?sample=1")).status_code == 400
                assert (await client.get("/unknown")).status_code == 404
                assert (
                    await client.get("/report", headers={"Cookie": "demo=1"})
                ).status_code == 400
                assert (
                    await client.request("GET", "/report", content=b"example")
                ).status_code == 400
                assert (await client.post("/report")).status_code == 405
                assert not calls

    asyncio.run(run())
