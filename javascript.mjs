import {createServer} from "node:http";
import {installDecoy} from "@paxarc/basic";

const decoy = installDecoy({
  service: "example-node",
  path: process.env.PAXARC_PATH,
  timelines: true,
  changelog: true,
  ghostPaths: ["/fixture-v1/archive", "/fixture-v1/report"],
  labyrinth: true,
  honeypots: true,
  noticePath: process.env.PAXARC_NOTICE_PATH,
  webhook: process.env.PAXARC_WEBHOOK || undefined,
});
const server = createServer((req, res) => decoy(req, res, () => {
  if (req.url === "/health") {
    res.writeHead(200, {"Content-Type": "application/json"});
    res.end(JSON.stringify({ok: true}));
  } else {
    res.writeHead(404).end();
  }
}));
server.listen(8041, "127.0.0.1", () => console.log("Example on loopback port 8041"));
