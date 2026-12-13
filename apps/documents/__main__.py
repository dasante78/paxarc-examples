"""Run the fictional library entirely in-process."""

import argparse
import asyncio
from pathlib import Path
from tempfile import TemporaryDirectory

import httpx
from paxarc import Defense, Policy
from paxarc.settings import Settings

from apps.documents.app import Library
from apps.identity import Member


async def run(store, policy=None, *, manual=False):
    library = Library(store, policy=policy)
    issue = library.sessions.issue
    reader = issue(Member("cobalt", "reader"))
    agent = issue(Member("cobalt", "assistant", can_export=True, is_agent=True))
    scheduled = issue(
        Member("cobalt", "daily-job", can_export=True, is_agent=True, scheduled=True)
    )
    async with httpx.AsyncClient(
        transport=httpx.ASGITransport(app=library.app), base_url="http://testserver"
    ) as client:
        assert (
            await client.get("/documents/cobalt/0", headers=reader)
        ).status_code == 200
        assert (
            await client.get("/documents/amber/0", headers=reader)
        ).status_code == 403
        assert (await client.post("/exports", headers=reader)).status_code == 403
        print("Reader opened their document. Other team and export access denied.")

        data = await client.post("/exports", headers=agent)
        assert data.status_code == 200
        labels, incident = await library.review_one()
        assert incident["state"] == "pending"
        print("Agent export served.", len(data.json()["titles"]), "rows.", labels)

        number = incident["id"]
        impact = store.preview(number)
        assert impact["successful"] == 1
        print("A temporary hold would affect one prior successful export.")
        # Simulated operator approval. In deployment, use a separate operator
        # account and verify expected job activity before taking any action.
        if manual:
            input(
                f"Review incident {number} and approve a full hold in the dashboard. Press Enter to test it. "
            )
            if store.preview(number)["state"] != "active":
                print("No active hold. Stopping before the second export.")
                return
        else:
            store.approve(number, expected_version=impact["current_version"])
        hold = await client.post("/exports", headers=agent)
        assert hold.status_code == 429 and library.exports_served == 1

        control = await client.post("/exports", headers=scheduled)
        assert control.status_code == 200
        labels, proposal = await library.review_one()
        assert labels["scheduler"] == "normal" and proposal is None
        print("Agent paused (429). The scheduled job completed (200).", labels)

        if manual:
            input("Roll back this hold in the dashboard. Press Enter to verify. ")
            if store.preview(number)["state"] != "rolled_back":
                print("No manual rollback recorded. Stopping here.")
                return
        else:
            store.rollback(number, expected_version=store.status()["version"])
        result = await client.post("/exports", headers=agent)
        assert result.status_code == 200
        print("Rollback restored the agent's access (200).")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--keep", type=Path, help="Create a NEW private demo workspace")
    parser.add_argument(
        "--manual", action="store_true", help="Wait for dashboard approval and rollback"
    )
    args = parser.parse_args()
    if args.manual and not args.keep:
        parser.error("--manual requires a new --keep directory")
    with TemporaryDirectory() as tmp:
        root = Path(tmp)
        if args.keep:
            root = args.keep
            if root.exists():
                parser.error(
                    "Choose a new directory. Existing workspaces are left untouched."
                )
            root.mkdir(mode=0o700)
        settings = Settings(mode="protect")
        settings.save(root)
        store = Defense(root / "defense.sqlite", mode="approval", threshold=10)
        policy = Policy.from_profile(
            settings.profile, mode=settings.mode, sensitive=("/exports",)
        )
        asyncio.run(run(store, policy, manual=args.manual))
        if args.keep:
            print(
                "Demo events retained. Run paxarc history with --home and the same directory."
            )


if __name__ == "__main__":
    main()
