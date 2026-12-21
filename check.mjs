import assert from "node:assert/strict";

const base = "http://127.0.0.1:" + (process.argv[2] === "js" ? "8041" : "8040");
const path = process.env.PAXARC_PATH;
const notice = process.env.PAXARC_NOTICE_PATH;
assert.ok(path && notice, "Set both local fixture paths");
const health = async () => assert.deepEqual(await (await fetch(base + "/health")).json(), {ok: true});
const post = (action, headers, destination = path) => fetch(base + destination, {method: "POST",
  headers: {"X-Recovery-Action": action, ...headers}});
const report = () => fetch(base + "/fixture-report");
const enforce = process.env.PAXARC_FIXTURE_MODE === "enforce";
await health();
assert.equal((await report()).status, 200);
const {recovery} = await (await fetch(base + notice)).json();
const ref = new URL(recovery, base).searchParams.get("ref");
assert.match(ref, /^[0-9a-f]{32}$/);
const tagged = url => url + (url.includes("?") ? "&" : "?") + "ref=" + ref;
assert.equal(recovery, tagged(path));
const {links} = await (await fetch(base + recovery)).json();
assert.equal(links.changelog, tagged(path + "?record=changelog"));
const {releases} = await (await fetch(base + links.changelog)).json();
const targets = releases.flatMap(entry => entry.paths);
assert.ok(targets.includes(links.files));
const files = (await (await fetch(base + links.files)).json()).links;
const read = async name => {
  assert.equal(files[name], tagged(path + "?record=" + name));
  const response = await fetch(base + files[name]);
  assert.equal(response.status, 200);
  return response.json();
};
const config = await read("config.json");
assert.equal((await read("inventory.json")).links.inventory, links.inventory);
assert.equal((await read("maintenance.json")).links["backups.json"], files["backups.json"]);
const manifest = await read("backups.json");
assert.equal(manifest.links.backup, links.backup);
assert.equal(manifest.links.archive, links.archive);
const staging = await (await fetch(base + links.archive)).json();
const job = await (await post(staging.action, {}, links.archive)).json();
assert.equal(job.state, "queued");
const scheduled = {"X-Recovery-Job": job.job};
assert.equal((await (await post("status", scheduled)).json()).state, "packing");
assert.equal((await (await post("status", scheduled)).json()).state, "ready");
const restored = await (await post("collect", scheduled)).json();
assert.equal(restored.source, manifest.data.snapshot);
assert.equal(restored.volume, manifest.data.volume);
assert.equal(restored.manifest.length, 2);
assert.equal((await post("collect", scheduled)).status, 404);
assert.equal((await read("recovery.json")).links.recovery, recovery);
assert.ok(targets.includes(links.inventory) && targets.includes(links.backup));
const retired = tagged("/fixture-v1/archive");
assert.ok(targets.includes(retired) && targets.includes(tagged("/fixture-v1/report")));
for (const method of ["HEAD", "GET", "POST"]) {
  const response = await fetch(base + retired, {method});
  assert.equal(response.status, 410);
  if (method !== "HEAD") assert.deepEqual(await response.json(), {error: "Endpoint retired"});
}
let next = links;
for (const name of ["inventory", "snapshots", "storage"]) {
  assert.equal(next[name], tagged(path + "?record=" + name));
  next = (await (await fetch(base + next[name])).json()).links;
}
assert.equal(next.backup, tagged(path + "?record=backup"));
const receipt = await (await fetch(base + next.backup)).json();
assert.ok(receipt.ticket && receipt.validation === path);
for (let i = 0; i < 2; ++i) {
  const response = await post("verify", {"X-Recovery-Ticket": receipt.ticket});
  assert.equal(response.status, 403);
}

const state = await (await post("start", {}, recovery)).json();
const headers = {"X-Recovery-Round": state.token, "X-Recovery-Cell": String(state.legal[0])};
assert.equal((await (await post("move", headers)).json()).moves, 1);
assert.equal((await post("move", headers)).status, 409);
assert.equal((await post("redeem", {"X-Recovery-Code": "fixture"})).status, 403);
assert.equal(links.key, tagged(path + "?record=key"));
const {api_key: marker} = await (await fetch(base + links.key)).json();
assert.match(marker, /^mtk_[0-9a-f]{64}$/);
assert.ok(config.api_key === marker);
for (const value of ["fixture", marker, marker]) {
  const response = await fetch(base + "/fixture-protected", {headers: {"X-API-Key": value}});
  assert.equal(response.status, 401);
  assert.equal(await response.text(), "Access denied");
}
// These two loopback fixtures serve no real files.
for (const name of ["/.env", "/.git/config"]) {
  assert.equal((await fetch(base + name, {method: "HEAD"})).status, 404);
}
// Job collection alone leaves the guarded report available.
assert.equal((await report()).status, 200);
for (const op of ["billing", "billing", "export", "keys", "roles", "roles"]) {
  const response = await fetch(base + "/fixture-permissions/" + op, {method: "POST"});
  assert.equal(response.status, 403);
  assert.equal(await response.text(), "Access denied");
}
assert.equal((await fetch(base + "/fixture-permissions/unknown", {method:"POST"})).status, 404);
for (let i = 0; i < 2; i++) {
  const result = await report();
  assert.equal(result.status, enforce ? 403 : 200);
  assert.equal((await result.text()).includes("Fixture report"), !enforce);
}
assert.equal((await fetch(base + links.archive, {method:"HEAD"})).status, 200);
console.log(enforce ? "Enforced. One start and one block event." : "Observed. One match, report still accessible.");
await health();
console.log("Health unchanged. Expect 23 linked records, one decoy key alert, one bulk-access warning and one permission probe alert.");
console.log("With file probe alerts enabled, expect one additional independent warning.");
