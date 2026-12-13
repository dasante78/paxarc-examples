# Paxarc with FastAPI

Add the guard before the first request. The stock example shows how to keep route handlers unchanged. Register one guard per application instance.

## Run the [example](app.py)

Use Python 3.11+ and Git. Run these commands in the cloned [examples repository](../../README.md) root.

```sh
python3 -m venv .venv
. .venv/bin/activate
python -m pip install -r requirements.txt
python scripts/run.py fastapi
```

In a second terminal, request the report three times in under a minute.

```sh
for i in 1 2 3; do
  curl -sS -o /dev/null -w 'HTTP %{http_code}\n' http://127.0.0.1:8040/report
done
```

The default Preview setting returns three 200s. Check the server terminal for `would_block rate_limit HTTP 200`. Stop it with Ctrl+C and restart with `PAXARC_MODE=protect python scripts/run.py fastapi`. Repeat the requests. Expect 200, 200, 429. The report handler ran twice. Request `/health` once to confirm its counter is separate.

## Add it to your project

Install Paxarc from the [source pin](../../requirements.txt) with the extras your project needs. The demo uses a tiny two-request allowance. The integration below uses the SDK’s default limits.

```python
from fastapi import FastAPI
from paxarc import Policy, protect

app = FastAPI()
guard = protect(app, Policy(mode="monitor", sensitive=("/report",)))
```

Keep access checks inside your routes. A FastAPI dependency runs after the outer guard. If you already have verified account state in an outer ASGI middleware, the guard can also use it to separate counters or preempt an explicitly denied request.

## Check a team permission

Run `python -m python.fastapi.permissions` from the repository root. This [in-memory example](permissions.py) sets a synthetic account and workspace in trusted server-side state before the guard. The member receives a 200. A visitor receives a 403 in both modes. In Preview the application enforces the decision. In Enforce Paxarc answers before the visitor reaches the handler. Keep the application check in place.

## Review a successful report

Run `python -m python.fastapi.review`. The [review script](review.py) sets `ReviewInbox(flagged_only=False)` to include successful requests. It sends an application-supplied `scheduled` boolean through a typed signal schema. A deterministic schedule check evaluates the queued event.

```text
Response 200 · allow
Queue 1 pending, 0 dropped
guard normal
schedule suspicious
```

For an optional second opinion, start your own local Ollama server with a previously installed model. One example is `OLLAMA_NO_CLOUD=1 OLLAMA_HOST=127.0.0.1:18539 ollama serve`. In a separate terminal with the virtual environment active, run this example.

```sh
python -m python.fastapi.review --ollama qwen2.5:1.5b --port 18539
```

Use the name of a model installed on your own computer. The optional step passes only fictional counts, status, time window, sensitive-route indicator and the scheduled flag to the selected loopback port. Paxarc classifies any network model as a remote destination, even on localhost. No provider key is required. If the model cannot respond, check its name and port and try the model-free version first.

The model may disagree with the schedule check. Both results are advisory and the original 200 is unchanged. In a running application, assign a worker to drain approved events, set limits and watch queue drops. Decide which ordinary requests may be reviewed and which fields may leave your process.

[All examples](../../README.md) · [See the blocking diagram](https://paxarc.com/engine/)
