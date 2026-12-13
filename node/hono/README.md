# Paxarc with Hono on Node.js

The Hono app runs behind Express on a local Node server. Paxarc checks the Express request before Hono receives it.

## Run the [example](app.js)

Use Node 22.13+, npm and Python 3.11+ for the Git helper and Git. Run these commands in the cloned [examples repository](../../README.md) root.

```sh
python3 scripts/fetch_sdk.py
npm ci --ignore-scripts
npm run hono
```

In a second terminal, request the report three times in under a minute.

```sh
for i in 1 2 3; do
  curl -sS -o /dev/null -w 'HTTP %{http_code}\n' http://127.0.0.1:8040/report
done
```

The default Preview setting returns three 200s. Check the server terminal for `would_block rate_limit HTTP 200`. Stop it with Ctrl+C and restart with `PAXARC_MODE=protect npm run hono`. Repeat the requests. Expect 200, 200, 429. The report handler ran twice. Request `/health` once to confirm its counter is separate.

## Add it to your project

In your own project install Paxarc with `npm install /absolute/path/to/paxarc-examples/.vendor/paxarc/sdk/js` after running the source helper above. The snippet uses the SDK’s default limits.

```js
import express from "express";
import { getRequestListener } from "@hono/node-server";
import { createGuard } from "@paxarc/basic";

const app = express();
const guard = createGuard({ mode: "monitor", sensitive: ["/report"] });
app.use(guard.middleware);
app.use(getRequestListener(routes.fetch));
```

Here `routes` is your Hono instance. The Node listener converts the incoming request for Hono. Preserve the request stream until Hono handles it and keep application access checks in Hono. This bridge requires a Node process with Express. For a worker or edge runtime, use its own supported controls. See the [Hono Node adapter](https://github.com/honojs/node-server).

[All examples](../../README.md) · [See the blocking diagram](https://paxarc.com/engine/)
