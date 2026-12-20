# AI Distraction examples

Place the 0.3 Paxarc source folder at `../paxarc`, next to this checkout. Both apps use only synthetic games and a health check. Run commands from this directory. Leave `PAXARC_WEBHOOK` unset for a local test.

## FastAPI

```sh
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python -m uvicorn fastapi_app:app --port 8040 --no-access-log
```

Open [FastAPI arcade](http://127.0.0.1:8040/_arcade/). With Node.js 20+ in a second terminal run `node check.mjs` for a scripted move.

## JavaScript

```sh
npm install --ignore-scripts --no-audit --no-fund
npm start
```

Open [Node arcade](http://127.0.0.1:8041/_arcade/) or run `node check.mjs js` in a second terminal. The example shows how to pass non-arcade requests to a plain Node handler. In Express, use `app.use(protect({ repo: "example/javascript" }))` before other middleware.

Both checks expect a single warning from the first legal move, a 409 on replay and an unchanged `/health` response. A game is a signal to investigate. It cannot establish intent, identity or access to a repo. To add a link, copy ARCADE.md from the SDK and replace its URL with your own hosted arcade.
