"""Toy HTTP gateway with a private loopback origin and three fixed GET routes."""

import os
from collections import deque
from contextlib import contextmanager
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from threading import Thread

import httpx
import uvicorn
from fastapi import FastAPI, Request, Response
from paxarc import Policy, protect

FIXTURES = {
    "/report": (200, b'{"report":"Fictional weekly totals","rows":8}'),
    "/private": (401, b'{"message":"Sign in first"}'),
    "/health": (200, b'{"ok":true}'),
}


class Origin(BaseHTTPRequestHandler):
    """Owned by the demo. Serve only fixed fictional responses."""

    def do_GET(self):
        status, body = FIXTURES.get(self.path, (404, b""))
        self.server.calls.append(
            (
                self.path if self.path in FIXTURES else "other",
                tuple(self.headers.keys()),
            )
        )
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, *args):
        pass


@contextmanager
def gateway(mode="monitor"):
    # Bind a new private origin. The client cannot choose the host or port.
    with ThreadingHTTPServer(("127.0.0.1", 0), Origin) as origin:
        origin.calls = deque(maxlen=16)
        thread = Thread(
            target=origin.serve_forever, kwargs={"poll_interval": 0.05}, daemon=True
        )
        thread.start()
        try:
            app = FastAPI(
                docs_url=None, redoc_url=None, openapi_url=None, redirect_slashes=False
            )
            policy = Policy(
                mode=mode, limit=2, failures=1, window=60, sensitive=tuple(FIXTURES)
            )
            guard = protect(
                app,
                policy,
                sink=lambda event: print(event.action, event.reason, event.status),
            )
            root = f"http://127.0.0.1:{origin.server_port}"

            def bind(path):
                async def forward(request: Request):
                    if request.url.query or any(
                        name in request.headers
                        for name in (
                            "authorization",
                            "cookie",
                            "content-length",
                            "transfer-encoding",
                        )
                    ):
                        return Response(status_code=400)
                    # Build a fresh request from the fixed route only. Do not copy
                    # caller headers, cookies, request bodies, host or query string.
                    try:
                        async with httpx.AsyncClient(
                            trust_env=False, follow_redirects=False, timeout=2
                        ) as client:
                            upstream = await client.get(root + path)
                    except httpx.HTTPError:
                        return Response(status_code=502)
                    return Response(
                        content=upstream.content,
                        status_code=upstream.status_code,
                        media_type="application/json",
                    )

                app.add_api_route(path, forward, methods=["GET"])

            for path in FIXTURES:
                bind(path)
            yield app, guard, origin.calls
        finally:
            origin.shutdown()
            thread.join()


if __name__ == "__main__":
    with gateway(os.getenv("PAXARC_MODE", "monitor")) as (app, _, _):
        uvicorn.run(
            app, host="127.0.0.1", port=8040, proxy_headers=False, access_log=False
        )
