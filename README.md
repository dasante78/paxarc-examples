# Paxarc examples

Connect [Paxarc](https://github.com/dasante78/paxarc) to an HTTP application and see exactly which requests reach your code. These small applications use fictional reports. The default examples run on your computer without model keys or a hosted account.

**Start with [FastAPI](python/fastapi/README.md)** · [Choose a framework](#choose-a-framework) · [Inspect a review](python/fastapi/README.md#review-a-successful-report) · [Preview and reverse a restriction](adaptive/README.md)

## Run a complete workflow

Use the [Python setup](#try-fastapi-in-two-terminals) or [Node setup](#node-setup) below. These walkthroughs make requests, check the actual responses and exit automatically.

| Application | Command | What you can verify |
| --- | --- | --- |
| [Protect case data, assistant actions and model spending](apps/actions/README.md) | `python -m apps.actions` | Share a rolling allowance across routes, verify a single approval and settle a model bill |
| [Private documents and delegated jobs](apps/documents/README.md) | `python -m apps.documents` | Permissions, a local classifier, approval, a 429 for one agent and rollback |
| [Inline export decisions](apps/documents/README.md#compare-an-inline-decision) | `python -m apps.documents.inline` | Learn a baseline, escalate unusual volume and compare shadow with enforced decisions |
| [Django workspace quotas](apps/tenants/README.md) | `python -m apps.tenants` | Share limits across workers, isolate tenants and update limits without restarting |
| [Express sign-in](apps/sessions/README.md) | `npm run sessions` | Session isolation, a false positive and a local scoring callback |

To review the events in your browser, [keep the synthetic workspace and open the private dashboard](apps/documents/README.md#investigate-the-two-jobs-locally). For an optional local model, see the [Ollama tutorial](python/fastapi/README.md#review-a-successful-report). Use [Docker](#run-fastapi-with-docker) for an isolated HTTP demo.

## Try FastAPI in two terminals

Use Git, Python 3.11 or later and a POSIX shell. All commands start at the repository root unless they include a clone step.

```sh
git clone https://github.com/dasante78/paxarc-examples.git
cd paxarc-examples
python3 -m venv .venv
. .venv/bin/activate
python -m pip install -r requirements.txt
python scripts/run.py fastapi
```

In a second terminal, request the same fictional report three times within a minute.

```sh
for i in 1 2 3; do
  curl -sS -o /dev/null -w 'HTTP %{http_code}\n' http://127.0.0.1:8040/report
done
```

In Preview, all three responses are **200**. Look at the first terminal. The third event says `would_block rate_limit HTTP 200`.

Stop the server with Ctrl+C and restart it in Enforce.

```sh
PAXARC_MODE=protect python scripts/run.py fastapi
```

Repeat the same three requests in the second terminal. Expect **200, 200, 429**. The last request stops before the report handler. Inspect the `Retry-After` header with `curl -i http://127.0.0.1:8040/report` within the same window.

## Choose a framework

Each example includes the application, setup steps and a guide to connecting your own project. The Python examples use the installation above. For Node, run the [Node setup](#node-setup) first.

| Framework | Run locally | Integration |
| --- | --- | --- |
| [FastAPI](python/fastapi/README.md) | `python scripts/run.py fastapi` | Install the guard on the application |
| [Django](python/django/README.md) | `python scripts/run.py django` or `python scripts/run.py django-wsgi` | Wrap either server entry point |
| [Flask](python/flask/README.md) | `python scripts/run.py flask` | Install on the WSGI application |
| [Starlette](python/starlette/README.md) | `python scripts/run.py starlette` | Register before startup |
| [ASGI](python/asgi/README.md) | `python scripts/run.py asgi` | Wrap a bare asynchronous application |
| [WSGI](python/wsgi/README.md) | `python scripts/run.py wsgi` | Wrap a synchronous callable |
| [Express](node/express/README.md) | `npm run express` | Express middleware |
| [Fastify](node/fastify/README.md) | `npm run fastify` | Fastify request hook |
| [Next.js](node/nextjs/README.md) | `npm run build:next` then `npm run next` | Custom Node server with Express |
| [NestJS](node/nestjs/README.md) | `npm run nest` | Nest’s Express adapter |
| [Hono](node/hono/README.md) | `npm run hono` | Express in front of Hono’s Node listener |

[Run a fixed loopback reverse proxy](python/proxy/README.md) to see Paxarc stop a request before a local origin server.

## Node setup

Use Git, Python 3.11+ for the source helper, Node 22.13+ and npm. The helper checks out the exact public commit in [requirements.txt](requirements.txt) under `.vendor/paxarc`. npm uses the SDK directly from that checkout. There is no need to publish or install a Paxarc npm release. No Python packages are needed for Node.

```sh
python3 scripts/fetch_sdk.py
npm ci --ignore-scripts
npm run express
```

Try the same requests as above. Stop the process and run `PAXARC_MODE=protect npm run express` to see the difference. To use the middleware in an existing Node app, install the SDK from the absolute path to `.vendor/paxarc/sdk/js` in your examples checkout. Only install the specific frameworks your app uses.

## What to observe

Each framework starts one loopback server on port 8040. Run one at a time. The app gives each of these three paths its own counter per connecting peer. A new window starts with the first request. Restarting a demo resets its counters.

| Route | Exercise within 60 seconds | Preview | Enforce |
| --- | --- | --- | --- |
| `GET /report` | Request the report three times | 200, 200, 200 | 200, 200, 429 |
| `GET /private` | Request the simulated sign-in twice | 401, 401 | 401, 429 |
| `GET /health` | Request once after either exercise | 200 | 200 |

The simulated 401 is a fixed fixture. The first failure is recorded when the application responds. The *next* request reaches the failure threshold. The health route demonstrates an independent counter and is also subject to the two-request allowance. Avoid using it for frequent readiness probes.

The example variable `PAXARC_MODE` accepts `monitor` (Preview), `alert` (continue and log warnings) and `protect` (Enforce). Values are read when starting the server. These deliberately small limits make the effects visible with a few requests. Choose real limits from your own application requirements.

## Go further

1. **Verify application permissions.** Run `python -m python.fastapi.permissions` to see a fictional workspace member and a visitor. The app denies the visitor in Preview. In Enforce, Paxarc can return 403 before the handler runs using the app’s verified decision.
2. **Review successful activity.** Run `python -m python.fastapi.review`. The report returns 200. A separate review flags that the job was unscheduled. See [local second opinions](python/fastapi/README.md#review-a-successful-report) to add an installed Ollama model.
3. **Bring your own model.** Run `python -m python.reviewers.ensemble` to compare [two local reviewers](python/reviewers/README.md) in cascade and parallel modes.
4. **Test a temporary restriction.** The [adaptive example](adaptive/README.md) covers preview, approval and rollback on fictional activity.

## Run FastAPI with Docker

```sh
docker build -t paxarc-example-fastapi:local .
docker run --rm --read-only -p 127.0.0.1:8040:8040 -e PAXARC_MODE=protect paxarc-example-fastapi:local
```

Use the same three `/report` requests. The container runs as an unprivileged user. The host port is loopback only. For an automated build and a temporary loopback test, run `sh scripts/check_docker.sh`.

## Test the examples

After setup, run the Python and Node checks from the repository root.

```sh
python -m pytest -q tests
NEXT_TELEMETRY_DISABLED=1 npm run build:next
npm test
```

The Python adapter suite invokes both Django entry points and every other Python application in memory. The proxy and Node tests open ephemeral loopback ports. The default tests simulate the optional model, so they require no external AI service. Docker is a separate smoke check. See [CI](.github/workflows/examples.yml).

## Operating boundaries and troubleshooting

- **Address already in use.** Stop the earlier demo or choose `python scripts/run.py fastapi --port 8050` or `PORT=8050 npm run express`. Use the matching port in your requests.
- **No 429 response.** Check the selected mode, request the same exact route within the same window and use one worker. A query string does not change the route counter.
- **SDK pin changed.** Preserve any local work, move the existing `.vendor/paxarc` checkout aside, rerun the helper and run `npm ci --ignore-scripts`. Reinstall Python dependencies after updating the pin.
- **Existing application.** Keep authentication and resource authorization in your application. Supply a verified principal before the guard if you want per-account counters. Avoid logging credentials, bodies, user identifiers and full request details.
- **Deployment.** These are local tutorials for an alpha. They use fictional data, short in-memory counters and development settings. Review the [engine’s operating limits](https://github.com/dasante78/paxarc/blob/main/SECURITY.md) before integrating. Use [private vulnerability reporting](https://github.com/dasante78/paxarc/security/advisories/new) for sensitive findings.

[Apache 2.0](LICENSE) · [Paxarc documentation](https://paxarc.com/docs/) · [Interactive request diagram](https://paxarc.com/engine/)
