# Paxarc with WSGI

Wrap your WSGI callable once before your HTTP server takes its first request.

## Run the [example](app.py)

Use Python 3.11+ and Git. Run these commands in the cloned [examples repository](../../README.md) root.

```sh
python3 -m venv .venv
. .venv/bin/activate
python -m pip install -r requirements.txt
python scripts/run.py wsgi
```

In a second terminal, request the report three times in under a minute.

```sh
for i in 1 2 3; do
  curl -sS -o /dev/null -w 'HTTP %{http_code}\n' http://127.0.0.1:8040/report
done
```

The default Preview setting returns three 200s. Check the server terminal for `would_block rate_limit HTTP 200`. Stop it with Ctrl+C and restart with `PAXARC_MODE=protect python scripts/run.py wsgi`. Repeat the requests. Expect 200, 200, 429. The report handler ran twice. Request `/health` once to confirm its counter is separate.

## Add it to your project

Install Paxarc from the [source pin](../../requirements.txt) with the extras your project needs. The demo uses a tiny two-request allowance. The integration below uses the SDK’s default limits.

```python
from paxarc import Policy, wrap_wsgi

def install(application):
    return wrap_wsgi(application, Policy(mode="monitor", sensitive=("/report",)))
```

The demo launcher uses Python’s local WSGI development server. In your application, leave server selection unchanged and serve the wrapped callable. Paxarc reads the decoded application-relative `PATH_INFO`. A trusted outer component can populate `environ["paxarc.state"]` for identity hooks. Keep route authorization in place.

[All examples](../../README.md) · [See the blocking diagram](https://paxarc.com/engine/)
