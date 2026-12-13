// Local session fixture. Replace the in-memory directory and test outcomes
// with your own authenticated identity provider and production session store.
import { randomBytes } from "node:crypto";
import express from "express";
import { Live, protect } from "@paxarc/basic";
import { ScoredModel } from "@paxarc/basic/models";

const freshId = () => randomBytes(32).toString("hex");

export function createPortal({ shadow = true, mode = "protect" } = {}) {
  const app = express();
  app.enable("strict routing");
  app.enable("case sensitive routing");
  app.disable("x-powered-by");
  const sessions = new Map();

  // Only the trusted local harness creates these short-lived, unauthenticated
  // sessions. The fixed outcomes stand in for identity provider callbacks.
  function issue(outcomes) {
    const id = freshId();
    sessions.set(id, { principal: freshId(), outcomes: [...outcomes], signedIn: false });
    return "portal=" + id;
  }

  app.use((req, res, next) => {
    res.set("Cache-Control", "no-store");
    const match = /^portal=([a-f0-9]{64})$/.exec(req.headers.cookie ?? "");
    const session = match && sessions.get(match[1]);
    if (!session) return res.sendStatus(401);
    req.sessionId = match[1];
    req.session = session;
    next();
  });

  // A teaching score. The predictor sees aggregate counts only. It has no
  // access to the session secret or the outcome of the current sign-in.
  const score = new ScoredModel(({ failures }) => failures > 0 ? 0.95 : 0.05);
  const live = new Live(score, {
    action: "throttle", shadow, retry: 60, timeout: 0.2, calls: 20,
  });
  const gate = protect({
    mode, failures: 2, window: 60, sensitive: ["/signin", "/dashboard"],
    principal: req => req.session.principal,
    live: { "/signin": live },
    sink: ({ reason, action, status }) => console.log(reason, action, status),
  });
  app.use(gate);

  app.post("/signin", (req, res) => {
    if (req.session.signedIn) return res.sendStatus(409);
    if (req.session.outcomes.shift() !== true) return res.sendStatus(401);
    // Rotate the session identifier at the change in privilege. Keep the
    // internal principal stable so counters remain attached to the session.
    sessions.delete(req.sessionId);
    const next = freshId();
    sessions.set(next, { ...req.session, signedIn: true });
    res.cookie("portal", next, { httpOnly: true, sameSite: "strict", secure: true });
    res.sendStatus(204);
  });
  app.get("/dashboard", (req, res) => {
    if (!req.session.signedIn) return res.sendStatus(401);
    res.json({ report: "Fictional weekly summary" });
  });

  return { app, issue, gate, live };
}
