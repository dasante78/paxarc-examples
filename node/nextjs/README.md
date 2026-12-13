# Paxarc with Next.js on a custom Node server

The [custom server](app.js) mounts an Express guard on three GET paths and forwards requests to Next.js [route handlers](app/). The build step is required after changing route files.

## Run the [example](app.js)

Use Node 22.13+, npm and Python 3.11+ for the Git helper and Git. Run these commands in the cloned [examples repository](../../README.md) root.

```sh
python3 scripts/fetch_sdk.py
npm ci --ignore-scripts
NEXT_TELEMETRY_DISABLED=1 npm run build:next
npm run next
```

In a second terminal, request the report three times in under a minute.

```sh
for i in 1 2 3; do
  curl -sS -o /dev/null -w 'HTTP %{http_code}\n' http://127.0.0.1:8040/report
done
```

The default Preview setting returns three 200s. Check the server terminal for `would_block rate_limit HTTP 200`. Stop it with Ctrl+C and restart with `PAXARC_MODE=protect npm run next`. Repeat the requests. Expect 200, 200, 429. The report handler ran twice. Request `/health` once to confirm its counter is separate.

## Add it to your project

In your own project install Paxarc with `npm install /absolute/path/to/paxarc-examples/.vendor/paxarc/sdk/js` after running the source helper above. The snippet uses the SDK’s default limits.

```js
import { createGuard } from "@paxarc/basic";

const guard = createGuard({ mode: "monitor", sensitive: ["/report"] });
app.get(["/report", "/private", "/health"], guard.middleware);
app.use((req, res) => handle(req, res));
```

Here `app` is an Express server and `handle` is the request handler from a prepared Next.js instance. The custom server runs with `npm run next`. Starting `next dev` or `next start` directly omits this server and its guard. Keep application permissions in the route handlers.

Only the listed paths and methods run through this example guard. Review route aliases, trailing slashes and rewrites before adapting it to another app. This setup is for self-hosted Node deployments with the [Next.js custom server](https://nextjs.org/docs/pages/guides/custom-server), outside managed Next.js and edge environments.

[All examples](../../README.md) · [See the blocking diagram](https://paxarc.com/engine/)
