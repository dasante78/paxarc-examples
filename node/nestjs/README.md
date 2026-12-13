# Paxarc with NestJS

This example uses Nest’s default Express adapter. The controller is plain JavaScript with decorator functions to avoid a compilation step.

## Run the [example](app.js)

Use Node 22.13+, npm and Python 3.11+ for the Git helper and Git. Run these commands in the cloned [examples repository](../../README.md) root.

```sh
python3 scripts/fetch_sdk.py
npm ci --ignore-scripts
npm run nest
```

In a second terminal, request the report three times in under a minute.

```sh
for i in 1 2 3; do
  curl -sS -o /dev/null -w 'HTTP %{http_code}\n' http://127.0.0.1:8040/report
done
```

The default Preview setting returns three 200s. Check the server terminal for `would_block rate_limit HTTP 200`. Stop it with Ctrl+C and restart with `PAXARC_MODE=protect npm run nest`. Repeat the requests. Expect 200, 200, 429. The report handler ran twice. Request `/health` once to confirm its counter is separate.

## Add it to your project

In your own project install Paxarc with `npm install /absolute/path/to/paxarc-examples/.vendor/paxarc/sdk/js` after running the source helper above. The snippet uses the SDK’s default limits.

```js
import { createGuard } from "@paxarc/basic";
import { NestFactory } from "@nestjs/core";

const app = await NestFactory.create(AppModule);
const guard = createGuard({ mode: "monitor", sensitive: ["/report"] });
app.use(guard.middleware);
await app.listen(8040, "127.0.0.1");
```

Use your existing `AppModule` and register the middleware in `bootstrap` before listening. Nest route guards run after Express middleware. Keep those permission checks in place and pass only previously verified identity to Paxarc. If you selected the Fastify adapter, use [Fastify integration](../fastify/README.md) in its own scope.

[All examples](../../README.md) · [See the blocking diagram](https://paxarc.com/engine/)
