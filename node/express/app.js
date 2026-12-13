import express from "express";
import { createGuard } from "@paxarc/basic";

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
app.get("/report", (_req, res) => res.json({ report: "Fictional weekly totals", rows: 8 }));
app.get("/private", (_req, res) => res.status(401).json({ message: "Sign in first" }));
app.get("/health", (_req, res) => res.json({ ok: true }));

const server = app.listen(Number(process.env.PORT ?? 8040), "127.0.0.1", () => {
  console.log(`Open http://127.0.0.1:${server.address().port}/report`);
});
