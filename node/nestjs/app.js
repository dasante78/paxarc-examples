import "reflect-metadata";
import { Controller, Get, HttpCode, Module } from "@nestjs/common";
import { NestFactory } from "@nestjs/core";
import { createGuard } from "@paxarc/basic";

// Apply Nest decorators as functions so this example runs in plain Node.js.
class Reports {
  report() { return { report: "Fictional weekly totals", rows: 8 }; }
  private() { return { message: "Sign in first" }; }
  health() { return { ok: true }; }
}
Controller()(Reports);
for (const name of ["report", "private", "health"]) {
  const descriptor = Object.getOwnPropertyDescriptor(Reports.prototype, name);
  Get(name)(Reports.prototype, name, descriptor);
  if (name === "private") HttpCode(401)(Reports.prototype, name, descriptor);
}
class AppModule {}
Module({ controllers: [Reports] })(AppModule);

const app = await NestFactory.create(AppModule, { logger: ["error"] });
const guard = createGuard({
  mode: process.env.PAXARC_MODE ?? "monitor",
  limit: 2,
  failures: 1,
  window: 60,
  sensitive: ["/report", "/private", "/health"],
  sink: ({ action, reason, status }) => console.log(action, reason, "HTTP", status),
});
app.use(guard.middleware);
await app.listen(Number(process.env.PORT ?? 8040), "127.0.0.1");
console.log(`Open ${await app.getUrl()}/report`);
