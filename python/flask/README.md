# Paxarc with Flask

Install Paxarc during app creation. An application factory should call the installer once for each new app.

## Run the [example](app.py)

Use Python 3.11+ and Git. Run these commands in the cloned [examples repository](../../README.md) root.

```sh
python3 -m venv .venv
. .venv/bin/activate
python -m pip install -r requirements.txt
python scripts/run.py flask
```

In a second terminal, request the report three times in under a minute.

```sh
for i in 1 2 3; do
  curl -sS -o /dev/null -w 'HTTP %{http_code}\n' http://127.0.0.1:8040/report
done
```

The default Preview setting returns three 200s. Check the server terminal for `would_block rate_limit HTTP 200`. Stop it with Ctrl+C and restart with `PAXARC_MODE=protect python scripts/run.py flask`. Repeat the requests. Expect 200, 200, 429. The report handler ran twice. Request `/health` once to confirm its counter is separate.

## Add it to your project

Install Paxarc from the [source pin](../../requirements.txt) with the extras your project needs. The demo uses a tiny two-request allowance. The integration below uses the SDK’s default limits.

```python
from flask import Flask
from paxarc import Policy, install_flask

def create_app():
    app = Flask(__name__)
    guard = install_flask(app, Policy(mode="monitor", sensitive=("/report",)))
    app.extensions["paxarc"] = guard
    return app
```

The installer wraps `app.wsgi_app`. A Flask `before_request` function runs later. Keep route-level access checks and supply any verified identity needed by Paxarc before the wrapper. In a factory use `app.extensions["paxarc"].events` for local inspection. Restarting the process resets the counters.

[All examples](../../README.md) · [See the blocking diagram](https://paxarc.com/engine/)
