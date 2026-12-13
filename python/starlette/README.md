# Paxarc with Starlette

Call the installer on your Starlette app before middleware is frozen at first startup.

## Run the [example](app.py)

Use Python 3.11+ and Git. Run these commands in the cloned [examples repository](../../README.md) root.

```sh
python3 -m venv .venv
. .venv/bin/activate
python -m pip install -r requirements.txt
python scripts/run.py starlette
```

In a second terminal, request the report three times in under a minute.

```sh
for i in 1 2 3; do
  curl -sS -o /dev/null -w 'HTTP %{http_code}\n' http://127.0.0.1:8040/report
done
```

The default Preview setting returns three 200s. Check the server terminal for `would_block rate_limit HTTP 200`. Stop it with Ctrl+C and restart with `PAXARC_MODE=protect python scripts/run.py starlette`. Repeat the requests. Expect 200, 200, 429. The report handler ran twice. Request `/health` once to confirm its counter is separate.

## Add it to your project

Install Paxarc from the [source pin](../../requirements.txt) with the extras your project needs. The demo uses a tiny two-request allowance. The integration below uses the SDK’s default limits.

```python
from paxarc import Policy, protect
from starlette.applications import Starlette

app = Starlette()
guard = protect(app, Policy(mode="monitor", sensitive=("/report",)))
```

When ordering middleware, verified identity must already be available to Paxarc at request entry. Keep object-level authorization in the app. The HTTP response start is when the Python guard records status. A later streaming failure cannot change that earlier observation. The default counters live in one process.

[All examples](../../README.md) · [See the blocking diagram](https://paxarc.com/engine/)
