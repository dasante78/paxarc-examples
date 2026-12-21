import {createServer} from "node:http";
import {DecoyKey, SessionGuard, VolumeMonitor, installDecoy} from "@paxarc/basic";

const service = "example-node";
const webhook = process.env.PAXARC_WEBHOOK || undefined;
const decoyKey = new DecoyKey({service, webhook});
const operations = new Map([
  ["/fixture-permissions/billing", "billing.edit"], ["/fixture-permissions/export", "data.export"],
  ["/fixture-permissions/keys", "keys.create"], ["/fixture-permissions/roles", "roles.edit"],
]);
// This loopback app represents one synthetic session. Never share a fixed
// identity across real users. Use verified auth middleware in production.
const volume = new VolumeMonitor({service, countLimit: 2, webhook});
const guard = new SessionGuard({
  service, actions: [...operations.values()], webhook,
  mode: process.env.PAXARC_FIXTURE_MODE ?? "observe",
  identify: () => ({workspace: "fixture-team", account: "fixture-account", client: "fixture-client"}),
});
const decoy = installDecoy({
  service, webhook, decoyKey, completionAlerts: true,
  decoyFiles: true,
  contain: true, guard,
  fileProbeAlerts: process.env.PAXARC_FILE_PROBE_ALERTS === "1",
  path: process.env.PAXARC_PATH,
  timelines: true,
  changelog: true,
  ghostPaths: ["/fixture-v1/archive", "/fixture-v1/report"],
  labyrinth: true,
  honeypots: true,
  noticePath: process.env.PAXARC_NOTICE_PATH,
});
const server = createServer((req, res) => decoy(req, res, () => {
  if (req.url === "/fixture-report" && req.method === "GET") {
    guard.protect(req, res, () => {
      const data = "Fixture report";
      res.once("finish", () => volume.completed({
        workspace: "fixture-team", account: "fixture-account", bytesSent: Buffer.byteLength(data),
      }));
      res.end(data);
    });
  } else if (req.url === "/health") {
    res.writeHead(200, {"Content-Type": "application/json"});
    res.end(JSON.stringify({ok: true}));
  } else if (req.method === "POST" && operations.has(req.url)) {
    // Local policy denies all four actions. Use verified identity in a real app.
    guard.denied(req, operations.get(req.url));
    res.writeHead(403).end("Access denied");
  } else if (req.url === "/fixture-protected" && req.method === "GET") {
    // Local fixture rejects every key. Use your existing failure branch in an app.
    decoyKey.observeRejected(req.headers["x-api-key"]);
    res.writeHead(401).end("Access denied");
  } else {
    res.writeHead(404).end();
  }
}));
server.listen(8041, "127.0.0.1", () => console.log("Example on loopback port 8041"));
