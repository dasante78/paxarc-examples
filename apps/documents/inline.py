"""Compare shadow with inline protection for the same delegated account."""

import asyncio
from pathlib import Path
from tempfile import TemporaryDirectory

import httpx
from paxarc import Behavior, Defense, Live
from paxarc.providers import ScoredModel

from apps.documents.app import REPORT_FIELDS, Library, facts
from apps.identity import Member
from python.reviewers.ensemble import JobSchedule


def score(signals):
    # A teaching adapter. Escalate a large change to the schedule reviewer.
    # Replace this function with a calibrated local predictor in a real app.
    return 0.50 if signals["unusual_volume"] else 0.02


def make_check(shadow):
    return Live(
        ScoredModel(score),
        escalate=JobSchedule(),
        behavior=Behavior(learning=3),
        learn=lambda scope: scope["state"]["member"].scheduled,
        volume=lambda scope: facts(scope)["record_count"],
        schema=REPORT_FIELDS,
        values=facts,
        action="throttle",
        shadow=shadow,
        retry=30,
        timeout=0.25,
        calls=20,
    )


async def run(store, shadow):
    live = make_check(shadow)
    library = Library(store, live={"/exports": live})

    def job(rows, scheduled):
        # The job system chooses the batch and schedule. All sessions below
        # refer to the same delegated identity and tenant.
        return library.sessions.issue(
            Member(
                "cobalt",
                "assistant",
                can_export=True,
                is_agent=True,
                scheduled=scheduled,
                batch_size=rows,
            )
        )

    try:
        async with httpx.AsyncClient(
            transport=httpx.ASGITransport(app=library.app), base_url="http://testserver"
        ) as client:
            for count in (6, 8, 7):
                response = await client.post("/exports", headers=job(count, True))
                assert (
                    response.status_code == 200
                    and len(response.json()["titles"]) == count
                )
            # No model can grant a reader export privileges.
            reader = library.sessions.issue(Member("cobalt", "reader"))
            assert (await client.post("/exports", headers=reader)).status_code == 403
            assert live.used == 3
            unusual = await client.post("/exports", headers=job(64, False))
            decision = live.decisions[-1]
            assert decision.labels == ("uncertain", "suspicious")
            assert "unusual_volume" in decision.evidence
            assert unusual.status_code == (200 if shadow else 429)
            assert library.exports_served == (4 if shadow else 3)
            print(
                "Shadow" if shadow else "Enforce",
                "unscheduled batch:",
                unusual.status_code,
                decision.labels,
                decision.evidence,
            )
            expected = await client.post("/exports", headers=job(64, True))
            assert live.decisions[-1].labels == ("uncertain", "normal")
            assert expected.status_code == 200
            print("Scheduled batch of the same size:", expected.status_code)
    finally:
        live.close()


if __name__ == "__main__":
    for shadow in (True, False):
        with TemporaryDirectory() as directory:
            asyncio.run(run(Defense(Path(directory) / "demo.sqlite"), shadow))
