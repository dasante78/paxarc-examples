# Put a guard in front of a local HTTP service

This [loopback example](app.py) starts an HTTP origin that serves fictional reports, then puts a FastAPI gateway in front of it. The origin binds an unused local port once at startup. The gateway can reach only that instance and its three fixed GET routes. No configurable target is accepted.

## Run the two services together

From the [repository root](../../README.md) with Python 3.11+ and Git installed, run the following commands.

```sh
python3 -m venv .venv
. .venv/bin/activate
python -m pip install -r requirements.txt
PAXARC_MODE=protect python -m python.proxy.app
```

In another terminal, request the fictional report three times.

```sh
for i in 1 2 3; do
  curl -i http://127.0.0.1:8040/report
done
curl -i http://127.0.0.1:8040/private
curl -i http://127.0.0.1:8040/health
```

The first two requests receive the origin’s 200 status and JSON response. Paxarc stops the third request with HTTP 429 and a retry delay. The origin never receives that request. The simulated private route returns 401 and the health route returns 200. Ctrl+C stops the gateway and its temporary origin.

## Where the decision happens

```text
Client → local gateway → Paxarc → permitted GET → fictional HTTP service
                            │                         │
                            └─ blocked → 429          └─ status and body → client
```

The gateway sends a fresh local request only after the guard allows it. Client headers, query strings, bodies and cookies are never copied. The application rejects requests with credentials, cookies, query strings or body framing on the example routes. The HTTP client ignores proxy environment settings and redirects. Only the status and body of the fixed JSON reply are returned. The gateway keeps recent upstream call metadata in memory so the [tests](../../tests/test_proxy.py) can verify which requests reached the origin.

For comparison, restart with `PAXARC_MODE=monitor python -m python.proxy.app`. You should see three 200s on the report and a `would_block` event. To run the isolated tests, use `python -m pytest -q tests/test_proxy.py`.

This is a teaching example for loopback only. Keep external traffic, actual credentials, customer data and production services out of the demo. For framework integration directly in your app, start with [FastAPI](../fastapi/README.md).
