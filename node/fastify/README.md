# Paxarc with Fastify 5

Use the Fastify entry point to add a request hook in the scope where your routes live.

## Run the [example](app.js)

Use Node 22.13+, npm and Python 3.11+ for the Git helper and Git. Run these commands in the cloned [examples repository](../../README.md) root.

```sh
python3 scripts/fetch_sdk.py
npm ci --ignore-scripts
npm run fastify
```

In a second terminal, request the report three times in under a minute.

```sh
for i in 1 2 3; do
  curl -sS -o /dev/null -w 'HTTP %{http_code}\n' http://127.0.0.1:8040/report
done
```

The default Preview setting returns three 200s. Check the server terminal for `would_block rate_limit HTTP 200`. Stop it with Ctrl+C and restart with `PAXARC_MODE=protect npm run fastify`. Repeat the requests. Expect 200, 200, 429. The report handler ran twice. Request `/health` once to confirm its counter is separate.

## Add it to your project

In your own project install Paxarc with `npm install /absolute/path/to/paxarc-examples/.vendor/paxarc/sdk/js` after running the source helper above. The snippet uses the SDK’s default limits.

```js
import { installFastify } from "@paxarc/basic/fastify";

const guard = installFastify(app, { mode: "monitor", sensitive: ["/report"] });
```

Register the guard before defining the protected routes. Its `onRequest` hook runs before body parsing and route validation. Put trusted identity resolution earlier in that scope and keep route-level authorization. Use paths that include any configured route prefix. A completed response updates `guard.events`.

[All examples](../../README.md) · [See the blocking diagram](https://paxarc.com/engine/)
