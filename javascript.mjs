import {createServer} from "node:http";
import {DecoyKey, PermissionMonitor, installDecoy} from "@paxarc/basic";

const service = "example-node";
const webhook = process.env.PAXARC_WEBHOOK || undefined;
const decoyKey = new DecoyKey({service, webhook});
const operations = new Map([
  ["/fixture-permissions/billing", "billing.edit"], ["/fixture-permissions/export", "data.export"],
  ["/fixture-permissions/keys", "keys.create"], ["/fixture-permissions/roles", "roles.edit"],
]);
const monitor = new PermissionMonitor({service, actions: [...operations.values()], webhook});
const decoy = installDecoy({
  service, webhook, decoyKey, completionAlerts: true,
  decoyFiles: true,
  contain: true,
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
  if (req.url === "/health") {
    res.writeHead(200, {"Content-Type": "application/json"});
    res.end(JSON.stringify({ok: true}));
  } else if (req.method === "POST" && operations.has(req.url)) {
    // Local policy denies all four actions. Use verified identity in a real app.
    monitor.denied({workspace: "fixture-team", account: "fixture-account", action: operations.get(req.url)});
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
