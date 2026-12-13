"""Check the action order and real HTTP results with local synthetic data."""

import asyncio

import pytest
from fastapi import HTTPException
from fastapi.testclient import TestClient
from paxarc import Policy

from apps.actions.__main__ import run
from apps.actions.app import CASES, Desk
from apps.identity import Member


def test_walkthrough(tmp_path):
    asyncio.run(run(tmp_path / "demo.sqlite"))


@pytest.mark.parametrize("mode", ["monitor", "protect"])
def test_permissions_and_unique_documents(tmp_path, mode):
    desk = Desk(tmp_path / "demo.sqlite", policy=Policy(mode=mode))
    reader = desk.sessions.issue(Member("cobalt", "alex"))
    with TestClient(desk.app) as client:
        assert client.get("/cases/cobalt/one-v1").status_code == 401
        assert client.get("/cases/amber/one-v1", headers=reader).status_code == 403
        assert client.post("/exports", headers=reader).status_code == 403
        assert client.get("/cases/cobalt/one-v1", headers=reader).status_code == 200
        assert client.get("/cases/cobalt/two-v1", headers=reader).status_code == 200
        # Two distinct snapshots already opened. A repeat still fits the
        # three-record limit. The denied third snapshot consumed no budget.
        denied = client.get("/cases/cobalt/three-v1", headers=reader)
        assert denied.status_code == 429 and "Refund" not in denied.text
        again = client.get("/cases/cobalt/one-v1", headers=reader)
        assert again.status_code == 200 and again.headers["cache-control"] == "no-store"
        assert client.get("/cases/cobalt/one-v1", headers=reader).status_code == 429


def test_shared_data_allowance_survives_a_restart(tmp_path):
    path = tmp_path / "demo.sqlite"
    desk = Desk(path)
    with TestClient(desk.app) as client:
        for name in ["alex", "sam"]:
            headers = desk.sessions.issue(Member("cobalt", name, can_export=True))
            assert client.post("/exports", headers=headers).status_code == 200
    restarted = Desk(path)
    with TestClient(restarted.app) as client:
        third = restarted.sessions.issue(Member("cobalt", "kim"))
        other = restarted.sessions.issue(Member("amber", "kim"))
        assert client.get("/cases/cobalt/one-v1", headers=third).status_code == 429
        assert client.get("/cases/amber/one-v1", headers=other).status_code == 200


def test_assistant_cannot_expand_the_grant(tmp_path):
    desk = Desk(tmp_path / "demo.sqlite")
    owner = Member("cobalt", "alex", can_export=True)
    agent = Member("cobalt", "alex", can_export=True, is_agent=True)
    with pytest.raises(HTTPException) as denied:
        desk.approve_share(agent, "one-v1", "billing")
    assert denied.value.status_code == 403
    ticket = desk.approve_share(owner, "one-v1", "billing")
    bare = desk.sessions.issue(agent)
    headers = {**bare, "X-Approval": ticket}
    other = desk.sessions.issue(Member("cobalt", "sam", can_export=True, is_agent=True))
    approved = "/share?case=one-v1&team=billing"
    with TestClient(desk.app) as client:
        assert client.post("/exports", headers=bare).status_code == 403
        assert client.get("/cases/cobalt/one-v1", headers=bare).status_code == 403
        assert client.post("/draft", headers=bare).status_code == 403
        assert client.post(approved, headers=bare).status_code == 403
        assert client.post(approved, headers={**headers, **other}).status_code == 403
        wrong_case = "/share?case=two-v1&team=billing"
        assert client.post(wrong_case, headers=headers).status_code == 403
        assert not desk.shared
        assert client.post(approved, headers=headers).status_code == 200
        assert len(desk.shared) == 1
        assert ticket not in repr(desk.guard.events)


def test_shared_model_cost_and_reconciliation(tmp_path):
    desk = Desk(tmp_path / "demo.sqlite")
    with TestClient(desk.app) as client:
        # Each actor has enough individual tokens. After three 8-unit bills,
        # the tenant has only 8 cost units left and needs 16 to reserve.
        for name in ["alex", "sam", "kim"]:
            headers = desk.sessions.issue(Member("cobalt", name))
            assert client.post("/draft", headers=headers).status_code == 200
        tenant = desk.sessions.issue(Member("cobalt", "jo"))
        assert client.post("/draft", headers=tenant).status_code == 429
        assert desk.model_calls == 3
        other = desk.sessions.issue(Member("amber", "jo"))
        assert client.post("/draft", headers=other).status_code == 200


def test_provider_error_leaves_the_maximum_reserved(tmp_path, monkeypatch):
    desk = Desk(tmp_path / "demo.sqlite")
    human = desk.sessions.issue(Member("cobalt", "alex"))

    def unknown_outcome():
        raise TimeoutError

    monkeypatch.setattr(desk, "generate", unknown_outcome)
    with TestClient(desk.app, raise_server_exceptions=False) as client:
        assert client.post("/draft", headers=human).status_code == 504
        assert client.post("/draft", headers=human).status_code == 429


def test_unavailable_store_stops_dispatch(tmp_path, monkeypatch):
    desk = Desk(tmp_path / "demo.sqlite")
    human = desk.sessions.issue(Member("cobalt", "alex"))

    def offline(*args, **kwargs):
        raise OSError("unavailable")

    monkeypatch.setattr(type(desk.gate), "reserve", offline)
    with TestClient(desk.app) as client:
        assert client.post("/draft", headers=human).status_code == 503
        assert desk.model_calls == 0


def test_request_guard_can_reject_before_the_action_gate(tmp_path):
    desk = Desk(tmp_path / "demo.sqlite", policy=Policy(mode="protect", limit=1))
    human = desk.sessions.issue(Member("cobalt", "alex"))
    with TestClient(desk.app) as client:
        assert client.post("/draft", headers=human).status_code == 200
        assert client.post("/draft", headers=human).status_code == 429
        assert desk.guard.events[-1].reason == "rate_limit"
        assert desk.model_calls == 1


def test_byte_limit_charges_the_encoded_response(tmp_path, monkeypatch):
    desk = Desk(tmp_path / "demo.sqlite")
    human = desk.sessions.issue(Member("cobalt", "alex"))
    # Fewer than 180 characters, but more than 180 serialized bytes.
    monkeypatch.setitem(CASES["cobalt"], "one-v1", "é" * 100)
    with TestClient(desk.app) as client:
        result = client.get("/cases/cobalt/one-v1", headers=human)
        assert result.status_code == 429 and "é" not in result.text
        assert client.get("/cases/cobalt/two-v1", headers=human).status_code == 200


@pytest.mark.parametrize("shadow", [True, False])
def test_export_review_uses_prior_reads_after_restart(tmp_path, shadow):
    class ExampleReviewer:
        def analyze(self, signals, prompt):
            if signals["prior_records"] and not signals["scheduled"]:
                return "suspicious"
            return "normal"

    path = tmp_path / "actions.sqlite"
    owner = Member("cobalt", "alex", can_export=True)
    desk = Desk(path)
    with TestClient(desk.app) as client:
        assert (
            client.get(
                "/cases/cobalt/one-v1", headers=desk.sessions.issue(owner)
            ).status_code
            == 200
        )
    restarted = Desk(path, reviewer=ExampleReviewer(), shadow=shadow)
    try:
        with TestClient(restarted.app) as client:
            unplanned = restarted.sessions.issue(owner)
            scheduled = restarted.sessions.issue(
                Member("cobalt", "alex", can_export=True, scheduled=True)
            )
            assert client.post("/exports", headers=unplanned).status_code == (
                200 if shadow else 429
            )
            assert restarted.review.decisions[-1].label == "suspicious"
            # If the shadow request used up the budget, even a normal label cannot restore it.
            assert client.post("/exports", headers=scheduled).status_code == (
                429 if shadow else 200
            )
            assert restarted.review.decisions[-1].label == "normal"
    finally:
        restarted.review.close()
