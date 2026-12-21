# Add AI Distraction to a running service

Both examples keep a normal health endpoint. An unlisted machine notice points to a JSON recovery challenge, a finite, fictional service inventory and two fake retrieval tickets. Fictional release notes point to these resources and two unused routes. Both examples enable all four optional decoys and attack timelines. The host serves no game page and never grants access. See the [SDK guide](https://github.com/dasante78/paxarc) for private inventory discovery, alerts and deployment limits.

Clone [the SDK](https://github.com/dasante78/paxarc) as `paxarc` beside this `paxarc-examples` directory. Use the 0.7 adapter API with Python 3.11+ and Node 20+. In each local terminal, from this directory, prepare disposable fixture paths. The two ghost routes in the source are local fixtures only. For deployment, supply unused paths from your own server settings. Keep them distinct from every real API route.

```sh
unset PAXARC_WEBHOOK
export PAXARC_NOTICE_PATH=/fixture-metadata
export PAXARC_PATH=/fixture-only
```

## FastAPI

```sh
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python -m uvicorn fastapi_app:app --host 127.0.0.1 --port 8040 --no-access-log
```

Run `node check.mjs` in a second terminal with the same variables. The decoy paths stay out of OpenAPI.

## Node

```sh
npm ci --ignore-scripts
npm start
```

Run `node check.mjs js` in a second terminal with the same variables. The handler delegates all other paths to the existing application.

## Check the results

Each check verifies health before and after the exercise. It follows the fictional changelog, checks a retired route with HEAD, GET and POST, follows three Labyrinth records to the fictional backup ticket, submits the ticket twice, makes one valid puzzle move, retries the spent move and submits an unissued access code. Every ticket validation returns 403.

Expect one each of `paxarc.changelog`, `paxarc.ghost` and `paxarc.ghost_action`. HEAD stays quiet. Also expect three local `paxarc.visit` records, three `paxarc.labyrinth` reads, a single `paxarc.honeypot` warning for the backup and one `paxarc.play`. No `paxarc.canary` should fire. All 11 records share one `timeline.id` because this check follows the returned links. The last one has `timeline.total` of 11 and the last eight timestamped steps. The link reference and the private timeline ID are different. The [complete experiment](https://github.com/dasante78/paxarc/tree/main/experiments) also verifies the issued puzzle code, ticket expiry and both options in isolation.

## Test alerts

With the webhook unset, run `.venv/bin/python -m paxarc test-alert` or `node ../paxarc/test-alert.mjs` from this directory. Each writes one synthetic `paxarc.test` event. No decoy request is necessary. To test a receiver, set `PAXARC_WEBHOOK` in your server environment and add `--require-webhook`. Confirm the matching event ID at your destination. See [the SDK guide](https://github.com/dasante78/paxarc#alerts).

To run only the original challenge in your own application, omit all four options and the timelines flag. Keep all discovery paths and optional HTTPS settings in server configuration. Never send real credentials.
