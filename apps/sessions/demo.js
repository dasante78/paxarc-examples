import assert from "node:assert/strict";
import { once } from "node:events";
import { pathToFileURL } from "node:url";
import { createPortal } from "./app.js";

export async function run(shadow) {
  const { app, issue, gate, live } = createPortal({ shadow });
  const server = app.listen(0, "127.0.0.1");
  await once(server, "listening");
  try {
    const origin = "http://127.0.0.1:" + server.address().port;
    // Test harness only. It transports one synthetic cookie explicitly, so
    // no browser or cookie jar is needed. Deploy actual sign-in over HTTPS.
    async function send(path, cookie) {
      const res = await fetch(origin + path, {
        method: path === "/signin" ? "POST" : "GET",
        headers: { cookie }, redirect: "error", signal: AbortSignal.timeout(4000),
      });
      await res.text();
      return res;
    }
    const first = issue([false, true]);
    const other = issue([true]);
    assert.equal((await send("/signin", first)).status, 401);
    const second = await send("/signin", first);
    assert.equal(second.status, shadow ? 204 : 429);
    if (!shadow) {
      assert.equal(second.headers.get("Retry-After"), "60");
      assert.equal(second.headers.get("Set-Cookie"), null);
      assert.equal((await send("/dashboard", first)).status, 401);
    }
    const control = await send("/signin", other);
    assert.equal(control.status, 204);
    const cookie = control.headers.get("Set-Cookie");
    // Keep transient identifiers out of test failure reports.
    assert.ok(/HttpOnly/i.test(cookie) && /Secure/i.test(cookie) && /SameSite=Strict/i.test(cookie));
    const rotated = cookie.split(";")[0];
    assert.ok(rotated !== other);
    assert.equal((await send("/dashboard", other)).status, 401);
    assert.equal((await send("/dashboard", rotated)).status, 200);
    assert.deepEqual(live.decisions.map(item => item.label), ["normal", "suspicious", "normal"]);
    const events = JSON.stringify(gate.events);
    assert.ok([first, other, rotated].every(c => !events.includes(c.split("=")[1])));
    console.log(shadow ? "Shadow" : "Enforce", "second sign-in", second.status, "control dashboard 200");
  } finally {
    await new Promise(resolve => server.close(resolve));
  }
}

if (process.argv[1] && import.meta.url === pathToFileURL(process.argv[1]).href) {
  await run(true);
  await run(false);
}
