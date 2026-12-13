import express from "express";
import { fileURLToPath } from "node:url";
import next from "next";
import { createGuard } from "@paxarc/basic";

const site = next({ dev: false, dir: fileURLToPath(new URL(".", import.meta.url)) });
await site.prepare();
const handle = site.getRequestHandler();

const app = express();
const guard = createGuard({
  mode: process.env.PAXARC_MODE ?? "monitor",
  limit: 2,
  failures: 1,
  window: 60,
  sensitive: ["/report", "/private", "/health"],
  sink: ({ action, reason, status }) => console.log(action, reason, "HTTP", status),
});
// Limit the guard to our demonstration endpoints, not Next.js assets.
app.get(["/report", "/private", "/health"], guard.middleware);
app.use((req, res) => handle(req, res));

const server = app.listen(Number(process.env.PORT ?? 8040), "127.0.0.1", () => {
  console.log(`Open http://127.0.0.1:${server.address().port}/report`);
});
