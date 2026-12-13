import express from "express";
import { Hono } from "hono";
import { getRequestListener } from "@hono/node-server";
import { createGuard } from "@paxarc/basic";

const routes = new Hono();
routes.get("/report", c => c.json({ report: "Fictional weekly totals", rows: 8 }));
routes.get("/private", c => c.json({ message: "Sign in first" }, 401));
routes.get("/health", c => c.json({ ok: true }));

// Express is the outer Node HTTP server. Keep the request stream intact for Hono.
const app = express();
const guard = createGuard({
  mode: process.env.PAXARC_MODE ?? "monitor",
  limit: 2,
  failures: 1,
  window: 60,
  sensitive: ["/report", "/private", "/health"],
  sink: ({ action, reason, status }) => console.log(action, reason, "HTTP", status),
});
app.use(guard.middleware);
app.use(getRequestListener(routes.fetch));

const server = app.listen(Number(process.env.PORT ?? 8040), "127.0.0.1", () => {
  console.log(`Open http://127.0.0.1:${server.address().port}/report`);
});
