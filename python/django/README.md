# Paxarc with Django

Choose the entry point used by your deployment. Use the ASGI example below if you normally start Uvicorn. The same demo can run under WSGI via `python scripts/run.py django-wsgi`.

## Run the [example](app.py)

Use Python 3.11+ and Git. Run these commands in the cloned [examples repository](../../README.md) root.

```sh
python3 -m venv .venv
. .venv/bin/activate
python -m pip install -r requirements.txt
python scripts/run.py django
```

In a second terminal, request the report three times in under a minute.

```sh
for i in 1 2 3; do
  curl -sS -o /dev/null -w 'HTTP %{http_code}\n' http://127.0.0.1:8040/report
done
```

The default Preview setting returns three 200s. Check the server terminal for `would_block rate_limit HTTP 200`. Stop it with Ctrl+C and restart with `PAXARC_MODE=protect python scripts/run.py django`. Repeat the requests. Expect 200, 200, 429. The report handler ran twice. Request `/health` once to confirm its counter is separate.

## Add it to your project

Install Paxarc from the [source pin](../../requirements.txt) with the extras your project needs. The demo uses a tiny two-request allowance. The integration below uses the SDK’s default limits.

```python
# In your existing project/asgi.py, after setting DJANGO_SETTINGS_MODULE
from django.core.asgi import get_asgi_application
from paxarc import Policy, wrap_asgi

application = wrap_asgi(
    get_asgi_application(), Policy(mode="monitor", sensitive=("/report",))
)
```

For a WSGI server, put the following in your existing `project/wsgi.py` after selecting your settings module.

```python
from django.core.wsgi import get_wsgi_application
from paxarc import Policy, wrap_wsgi

application = wrap_wsgi(
    get_wsgi_application(), Policy(mode="monitor", sensitive=("/report",))
)
```

The demo configures Django without a database, creates a temporary secret and restricts host names. Keep your existing project settings, sessions, authentication and CSRF protections. Mount only the wrapper your server starts. Select the exact path, including a trailing slash if your Django URL requires one.

Django’s internal authentication middleware runs after this wrapper. To count by user, obtain a verified principal in a trusted outer layer. Otherwise the connecting peer identifies the counter. Application authorization remains mandatory. Inspect `application.guard.events` locally to compare status and action.

[All examples](../../README.md) · [See the blocking diagram](https://paxarc.com/engine/)
