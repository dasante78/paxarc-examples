import asyncio

from python.fastapi import permissions, review


def test_permission_checks_preserve_application_authorization():
    for mode in ("monitor", "protect"):
        allowed, denied, visits = asyncio.run(permissions.run(mode))
        assert allowed == (200, "allow")
        assert denied == (403, "block" if mode == "protect" else "would_block")
        assert visits == (["member"] if mode == "protect" else ["member", "visitor"])


def test_optional_review():
    status, findings = asyncio.run(review.run())
    assert status == 200
    assert [(f.source, f.label) for f in findings] == [
        ("guard", "normal"),
        ("schedule", "suspicious"),
    ]


def test_local_second_opinion(monkeypatch):
    class FakeModel:
        def __init__(self, endpoint, model, **options):
            assert endpoint == "http://127.0.0.1:11434/api/chat"
            assert model == "example" and options["ollama"]

        def analyze(self, signals, prompt):
            assert set(signals) == {
                "scheduled",
                "status",
                "requests",
                "failures",
                "window",
                "sensitive",
            }
            assert signals["scheduled"] is False
            return "suspicious"

    monkeypatch.setattr(review, "ChatModel", FakeModel)
    status, findings = asyncio.run(review.run("example"))
    assert status == 200 and findings[-1].source == "ollama"
    assert findings[-1].label == "suspicious"
