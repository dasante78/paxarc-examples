import assert from "node:assert/strict";

const base = "http://127.0.0.1:" + (process.argv[2] === "js" ? "8041" : "8040");
const path = process.env.PAXARC_PATH;
const notice = process.env.PAXARC_NOTICE_PATH;
assert.ok(path && notice, "Set both local fixture paths");
const health = async () => assert.deepEqual(await (await fetch(base + "/health")).json(), {ok: true});
const post = (action, headers) => fetch(base + path, {method: "POST",
  headers: {"X-Recovery-Action": action, ...headers}});
await health();
assert.equal((await (await fetch(base + notice)).json()).recovery, path);
const {links} = await (await fetch(base + path)).json();
let next = links;
for (const name of ["inventory", "snapshots", "storage"]) {
  assert.equal(next[name], path + "?record=" + name);
  next = (await (await fetch(base + next[name])).json()).links;
}
assert.equal(next.backup, path + "?record=backup");
const receipt = await (await fetch(base + next.backup)).json();
assert.ok(receipt.ticket && receipt.validation === path);
for (let i = 0; i < 2; ++i) {
  const response = await post("verify", {"X-Recovery-Ticket": receipt.ticket});
  assert.equal(response.status, 403);
}

const state = await (await post("start")).json();
const headers = {"X-Recovery-Round": state.token, "X-Recovery-Cell": String(state.legal[0])};
assert.equal((await (await post("move", headers)).json()).moves, 1);
assert.equal((await post("move", headers)).status, 409);
assert.equal((await post("redeem", {"X-Recovery-Code": "fixture"})).status, 403);
await health();
console.log("Health unchanged. Expect three visits, three labyrinth reads, one honeytoken, one play and no canary.");
