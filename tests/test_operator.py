"""Exercise the installed CLI and FastAPI on one private, throwaway store."""

import json
import os
from pathlib import Path
import subprocess
import sys
from time import monotonic, sleep

import httpx


def test_operator(tmp_path):
    env = {k: v for k, v in os.environ.items() if not k.startswith("PAXARC_")}
    env["PAXARC_HOME"] = str(tmp_path / "state")
    cli = str(Path(sys.executable).with_name("paxarc"))

    def run(*args):
        return subprocess.check_output([cli, *args], env=env, text=True)

    run("setup", "--mode", "protect", "--threshold", "2", "--ttl", "300")
    assert not json.loads(run("doctor"))["provider_contacted"]
    # Ask the OS for a free port. The application inherits this listening socket.
    import socket

    with socket.socket() as listener:
        listener.bind(("127.0.0.1", 0))
        port = listener.getsockname()[1]
        fd = listener.fileno()
        process = subprocess.Popen(
            [
                sys.executable,
                "-m",
                "uvicorn",
                "adaptive.app:app",
                "--fd",
                str(fd),
                "--no-proxy-headers",
            ],
            env=env,
            pass_fds=(fd,),
        )
        try:
            with httpx.Client(
                base_url=f"http://127.0.0.1:{port}", trust_env=False
            ) as api:
                deadline = monotonic() + 10
                while True:
                    try:
                        assert api.get("/health").status_code == 200
                        break
                    except httpx.ConnectError:
                        assert process.poll() is None and monotonic() < deadline
                        sleep(0.05)
                assert [api.get("/export").status_code for _ in range(2)] == [200, 200]
                assert json.loads(run("incidents"))[0]["state"] == "pending"
                assert json.loads(run("preview", "1"))["current_version"] == 0
                run("approve", "1", "--version", "0")
                response = api.get("/export")
                assert (
                    response.status_code == 429
                    and int(response.headers["retry-after"]) > 0
                )
                assert api.get("/health").status_code == 200
                assert json.loads(run("preview", "1"))["current_version"] == 1
                run("rollback", "1", "--version", "1")
                assert api.get("/export").status_code == 200
                assert "rolled_back" in run("history")
                assert "<html" in run("investigate", "--format", "html")
        finally:
            process.terminate()
            process.wait(timeout=10)
