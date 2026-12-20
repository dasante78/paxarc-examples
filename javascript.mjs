import {createServer} from "node:http";
import {protect} from "@paxarc/basic";

const arcade = protect({repo: "example/javascript", webhook: process.env.PAXARC_WEBHOOK});
const server = createServer((req, res) => arcade(req, res, () => {
  if (req.url === "/health") {
    res.writeHead(200, {"Content-Type": "application/json"});
    res.end(JSON.stringify({ok: true}));
  } else {
    res.writeHead(404).end();
  }
}));
server.listen(8041, "127.0.0.1", () => console.log("http://127.0.0.1:8041/_arcade/"));
