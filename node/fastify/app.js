import Fastify from "fastify";
import { installFastify } from "@paxarc/basic/fastify";

const app = Fastify();
installFastify(app, {
  mode: process.env.PAXARC_MODE ?? "monitor",
  limit: 2,
  failures: 1,
  window: 60,
  sensitive: ["/report", "/private", "/health"],
  sink: ({ action, reason, status }) => console.log(action, reason, "HTTP", status),
});

app.get("/report", async () => ({ report: "Fictional weekly totals", rows: 8 }));
app.get("/private", async (_request, reply) => reply.code(401).send({ message: "Sign in first" }));
app.get("/health", async () => ({ ok: true }));

const address = await app.listen({ port: Number(process.env.PORT ?? 8040), host: "127.0.0.1" });
console.log(`Open ${address}/report`);
