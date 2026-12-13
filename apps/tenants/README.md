# Share a Django workspace quota across workers

The fictional reporting app lets two Cobalt members request monthly totals. They share an allowance of two calls per minute. An Amber member with the same account number has a separate allowance. The server derives the workspace from an authenticated session.

## Run it

From the [examples checkout](../../README.md), use Python 3.11+ and a local POSIX filesystem. Use your activated environment if already installed.

```sh
python3 -m venv .venv
. .venv/bin/activate
python -m pip install -r requirements.txt
python -m apps.tenants
```

[The scenario](__main__.py) starts two Django ASGI application instances in one process. They open separate connections to the same private SQLite file. A fresh instance then reads the same state. The script exits and the temporary directory is removed. No listening port or external calls are required.

| Step | Expected result |
| --- | --- |
| First user on the first worker | 200 |
| Second user on another worker | 200 |
| First user on a newly initialized worker | 429 with a retry time |
| Same user on a different operation | 200 |
| Same account number in another workspace | 200 with Amber’s own totals |
| Viewer without report access | 403 from the application |
| Operator increases Cobalt’s allowance to five | 200 without a server restart |

## Connect your project

[The Django app](app.py) uses `wrap_asgi` in front of the existing application. Replace [the fixture session directory](../identity.py) with an outer authentication service or verified middleware. Django middleware inside the wrapper runs too late to supply this identity. Keep authorization in the view and retain the project’s own settings and CSRF protections.

The scope combines the verified team, user and `monthly.totals` operation. The app also supplies a tenant-qualified principal for the ordinary rate limits. Configure the tenant cap from a separate operator process and use the current version for each edit.

```python
version = store.status()["version"]
store.set_limit("monthly.totals", 2, tenant="cobalt", expected_version=version)
```

All attempts in the scope count toward the shared cap. Raising the cap keeps prior usage. A stale version means someone else changed policy. Review the new state before proceeding. Leave adequate capacity for authorized work and keep credentials and records out of logs.

This demonstration shares SQLite on one machine. For multiple hosts, review the [experimental coordinator](https://github.com/dasante78/paxarc/blob/main/docs/coordinator.md). Use [the basic Django guide](../../python/django/README.md) for running a listening ASGI or WSGI demo. Use [the export investigation guide](../documents/README.md) to see scoped holds and background review.
