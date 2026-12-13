# Paxarc with Express 5

Use the guard before registering the routes you want it to cover. The [demo](app.js) applies it at the root.

## Run the [example](app.js)

Use Node 22.13+, npm and Python 3.11+ for the Git helper and Git. Run these commands in the cloned [examples repository](../../README.md) root.

```sh
python3 scripts/fetch_sdk.py
npm ci --ignore-scripts
npm run express
```

In a second terminal, request the report three times in under a minute.

```sh
for i in 1 2 3; do
  curl -sS -o /dev/null -w 'HTTP %{http_code}\n' http://127.0.0.1:8040/report
done
```

The default Preview setting returns three 200s. Check the server terminal for `would_block rate_limit HTTP 200`. Stop it with Ctrl+C and restart with `PAXARC_MODE=protect npm run express`. Repeat the requests. Expect 200, 200, 429. The report handler ran twice. Request `/health` once to confirm its counter is separate.

## Add it to your project

In your own project install Paxarc with `npm install /absolute/path/to/paxarc-examples/.vendor/paxarc/sdk/js` after running the source helper above. The snippet uses the SDK’s default limits.

```js
import { createGuard } from "@paxarc/basic";

const guard = createGuard({ mode: "monitor", sensitive: ["/report"] });
app.use(guard.middleware);
```

If you have a session middleware, register it first and supply a synchronous principal from trusted state. A router mounted under a prefix sees a path relative to its mount. Pick a fixed sensitive path that matches the guard’s actual view. Use `guard.events` to inspect the local history.

[All examples](../../README.md) · [See the blocking diagram](https://paxarc.com/engine/)
