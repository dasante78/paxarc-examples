"""Test the complete tutorials against the installed package."""

import asyncio
import json
import os
import subprocess
import sys

import httpx
import pytest
from paxarc import Defense, Policy

from apps.documents.app import Library
from apps.documents.inline import run as inline
from apps.identity import Member


@pytest.mark.parametrize("mode", ["monitor", "protect"])
def test_application_still_authorizes(tmp_path, mode):
    async def run():
        library = Library(
            Defense(tmp_path / "private.sqlite"), policy=Policy(mode=mode)
        )
        viewer = library.sessions.issue(Member("cobalt", "viewer"))
        agent = library.sessions.issue(
            Member("cobalt", "writer", can_export=True, is_agent=True)
        )
        async with httpx.AsyncClient(
            transport=httpx.ASGITransport(app=library.app), base_url="http://testserver"
        ) as client:
            assert (await client.post("/exports")).status_code == 401
            assert (await client.post("/exports", headers=viewer)).status_code == 403
            assert (
                await client.get("/documents/cobalt/0", headers=agent)
            ).status_code == 403
            assert (
                await client.get("/documents/amber/0", headers=viewer)
            ).status_code == 403
            allowed = await client.get("/documents/cobalt/0", headers=viewer)
            assert allowed.status_code == 200
            assert allowed.headers["cache-control"] == "no-store"
            assert library.pending.empty() and library.exports_served == 0
            result = await client.post("/exports", headers=agent)
            assert result.status_code == 200
            event = library.guard.events[-1]
            assert event.signals == {"record_count": 64, "scheduled": False}
            labels, proposal = await library.review_one()
            assert labels["scheduler"] == "suspicious"
            assert proposal["state"] == "pending"
            # Keep sensitive data out of assertion failure output.
            private = (
                agent["Authorization"],
                viewer["Authorization"],
                "Design note",
                "cobalt",
                "writer",
            )
            recorded = repr(library.guard.events) + json.dumps(library.store.events())
            assert all(item not in recorded for item in private)

    asyncio.run(run())


@pytest.mark.parametrize("shadow", [True, False])
def test_inline_decision(tmp_path, shadow):
    asyncio.run(inline(Defense(tmp_path / "private.sqlite"), shadow))


def test_operator_fixture(tmp_path):
    directory = tmp_path / "demo"
    cmd = [sys.executable, "-m", "apps.documents", "--keep", str(directory)]
    subprocess.run(cmd, check=True, timeout=20)
    state = Defense(directory / "defense.sqlite", create=False)
    assert state.status()["active"] == 0
    assert [row["action"] for row in reversed(state.history())] == [
        "pending",
        "active",
        "rolled_back",
    ]
    env = {k: v for k, v in os.environ.items() if not k.startswith("PAXARC_")}
    args = [
        sys.executable,
        "-m",
        "paxarc.cli",
        "investigate",
        "--home",
        str(directory),
        "--format",
        "json",
    ]
    report = subprocess.check_output(args, text=True, timeout=15, env=env)
    assert json.loads(report)["actions"]["block"] == 1
    assert "Design note" not in report and "cobalt" not in report

    def command(*args):
        return json.loads(
            subprocess.check_output(
                [sys.executable, "-m", "paxarc.cli", *args, "--home", str(directory)],
                text=True,
                timeout=15,
                env=env,
            )
        )

    first = command("supervise", "--once", "--propose")
    assert first["reviewed"] >= 2 and first["unavailable"] == 0
    assert command("supervise", "--once", "--propose")["reviewed"] == 0
    assert all(row["provider"] == "statistics" for row in command("analyses"))
    # The demo may only initialize a new workspace.
    retry = subprocess.run(cmd, timeout=20, capture_output=True, check=False)
    assert retry.returncode != 0
    assert state.status()["version"] == 2


def test_tenant_cap():
    # Run the Django settings module in its own Python process.
    subprocess.run([sys.executable, "-m", "apps.tenants"], check=True, timeout=20)


def test_manual_approval_from_separate_connection(tmp_path, monkeypatch):
    from apps.documents.__main__ import run

    path = tmp_path / "private.sqlite"
    store = Defense(path)
    operator = Defense(path, create=False)
    actions = iter((operator.approve, operator.rollback))

    def respond(_prompt):
        next(actions)(1, expected_version=operator.preview(1)["current_version"])

    monkeypatch.setattr("builtins.input", respond)
    asyncio.run(run(store, manual=True))
    assert store.preview(1)["state"] == "rolled_back"
    assert [row["status"] for row in reversed(store.events())] == [200, 429, 200, 200]
