# Add AI Distraction to a running service

Both examples keep a normal health endpoint. An unlisted machine notice points to a JSON recovery challenge, a finite, fictional service inventory and two fake retrieval tickets. The examples turn on both optional features. The host serves no game page and never grants access. See the [SDK guide](https://github.com/dasante78/paxarc) for private inventory discovery, alerts and deployment limits.

Clone [the SDK](https://github.com/dasante78/paxarc) as `paxarc` beside this `paxarc-examples` directory. Use the 0.5 alpha 2 adapter API with Python 3.11+ and Node 20+. In each local terminal, from this directory, prepare disposable fixture paths. Choose your own unused paths for deployment.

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

Each check verifies health before and after the exercise. It follows three Labyrinth records to the fictional backup ticket, submits the ticket twice, makes one valid puzzle move, retries the spent move and submits an unissued access code. Every ticket validation returns 403.

Expect three local `paxarc.visit` records, three `paxarc.labyrinth` reads, a single `paxarc.honeypot` warning for the backup and one `paxarc.play`. No `paxarc.canary` should fire. The [complete experiment](https://github.com/dasante78/paxarc/tree/main/experiments) also verifies the issued puzzle code, ticket expiry and both options in isolation.

To run only the original challenge in your own application, omit both flags. Keep all discovery paths and optional HTTPS settings in server configuration. Never send real credentials.
