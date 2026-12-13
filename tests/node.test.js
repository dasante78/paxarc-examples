import { test } from "node:test";
import assert from "node:assert/strict";
import { spawn } from "node:child_process";
import { once } from "node:events";
import { setTimeout as wait } from "node:timers/promises";

for (const name of ["express", "fastify", "nextjs", "nestjs", "hono"]) {
  for (const mode of ["monitor", "alert", "protect"]) {
    test(`${name} · ${mode}`, { timeout: 30000 }, async t => {
      const child = spawn(process.execPath, [`node/${name}/app.js`], {
        env: { ...process.env, PORT: "0", PAXARC_MODE: mode, NEXT_TELEMETRY_DISABLED: "1" },
        stdio: ["ignore", "pipe", "pipe"],
      });
      const exited = once(child, "exit");
      t.after(async () => {
        if (child.exitCode === null) child.kill();
        await exited;
      });
      let output = "";
      child.stdout.on("data", line => { output += line; });
      child.stderr.on("data", line => { output += line; });
      for (let i = 0; i < 400 && !output.includes("Open http://"); i++) {
        if (child.exitCode !== null) break;
        await wait(50);
      }
      const origin = output.match(/Open (http:\/\/127\.0\.0\.1:\d+)\/report/)?.[1];
      assert.ok(origin, `No loopback server. Output: ${output}`);
      const enforced = mode === "protect";
      async function check(path, status) {
        const response = await fetch(origin + path, { redirect: "error", signal: AbortSignal.timeout(3000) });
        assert.equal(response.status, status, path);
        const text = await response.text();
        if (status === 429) {
          assert.ok(Number(response.headers.get("retry-after")) > 0);
          assert.equal(text, "");
        } else if (path === "/health") {
          assert.equal(JSON.parse(text).ok, true);
        } else if (path === "/report") {
          assert.equal(JSON.parse(text).rows, 8);
        }
      }
      await check("/report", 200);
      await check("/report", 200);
      await check("/report", enforced ? 429 : 200);
      await check("/private", 401);
      await check("/private", enforced ? 429 : 401);
      await check("/health", 200);
      assert.match(output, enforced ? /block rate_limit HTTP 429/ : /would_block rate_limit HTTP 200/);
    });
  }
}
