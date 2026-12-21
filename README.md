# Add AI Distraction to a running service

Both examples keep a normal health endpoint. An unlisted machine notice points to a separate JSON recovery challenge. The host serves no game page and never grants access. See the [SDK guide](https://github.com/dasante78/paxarc) for private inventory discovery, alerts and deployment limits.

Clone [the SDK](https://github.com/dasante78/paxarc) as `paxarc` beside this `paxarc-examples` directory. Use the 0.4 adapter API with Python 3.11+ and Node 20+. In each local terminal, from this directory, prepare disposable fixture paths. Choose your own unused paths for deployment.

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

Each check expects unchanged health responses, one accepted move, a rejected replay and denied access for an unissued value. Look for two local `paxarc.visit` records and one `paxarc.play`. There should be no `paxarc.canary`. The [complete experiment](https://github.com/dasante78/paxarc/tree/main/experiments) also checks attempted use of an issued code. Set a trusted HTTPS receiver only in your server configuration when testing delivery. Never include real credentials in a challenge.
