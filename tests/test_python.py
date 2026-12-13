"""Run each standalone app with fresh settings and in-memory HTTP clients."""

import asyncio
import os
import subprocess
import sys
from importlib import import_module
from pathlib import Path

import httpx
import pytest
from werkzeug.test import Client


@pytest.mark.parametrize("mode", ["monitor", "alert", "protect"])
@pytest.mark.parametrize(
    "name", ["fastapi", "django", "django-wsgi", "flask", "starlette", "asgi", "wsgi"]
)
def test_example(name, mode):
    subprocess.run(
        [sys.executable, "-m", "tests.test_python", name],
        env={**os.environ, "PAXARC_MODE": mode},
        cwd=Path(__file__).resolve().parents[1],
        check=True,
        timeout=20,
    )


async def exercise(name):
    mod = import_module(f"python.{name.removesuffix('-wsgi')}.app")
    app = mod.wsgi_app if name == "django-wsgi" else mod.app
    guard = getattr(mod, "guard", None) or app.guard
    is_wsgi = name in ("django-wsgi", "flask", "wsgi")
    transport = httpx.ASGITransport(app=app)
    wsgi = Client(app)
    enforce = os.environ["PAXARC_MODE"] == "protect"
    checks = [
        ("/report", 200),
        ("/report", 200),
        ("/report", 429 if enforce else 200),
        ("/private", 401),
        ("/private", 429 if enforce else 401),
        ("/health", 200),
    ]
    async with httpx.AsyncClient(
        transport=transport, base_url="http://testserver"
    ) as client:
        for path, status in checks:
            result = wsgi.get(path) if is_wsgi else await client.get(path)
            assert result.status_code == status, (path, result.status_code)
            if status == 429:
                assert int(result.headers["Retry-After"]) > 0
                assert not (result.data if is_wsgi else result.content)
            elif status == 200:
                data = result.json if is_wsgi else result.json()
                assert data.get("rows") == 8 if path == "/report" else data["ok"]
    assert len(guard.events) == 6
    assert guard.events[2].action == ("block" if enforce else "would_block")
    assert guard.events[2].reason == "rate_limit"
    assert guard.events[4].reason == "auth_limit"
    assert guard.events[5].action == "allow"


if __name__ == "__main__":
    asyncio.run(exercise(sys.argv[1]))
