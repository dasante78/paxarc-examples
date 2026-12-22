// In-process Node example. Uses a synthetic record and a local alert inbox.
import assert from "node:assert/strict";
import {Extensions, installDecoy} from "@paxarc/basic";

for (const mode of ["observe", "enforce"]) {
  const inbox = [];
  const extensions = new Extensions({service: "orders", mode})
    .decoy("ledger", {title: "Audit ledger", data: {batch: "Sample 42"}})
    .detector("ledger-read", e => e.evidence.resource === "x-ledger")
    .detector("review", e => e.evidence.signals?.includes("on-hold") ?? false)
    .policy("hold-export", e => e.evidence.operation === "orders.export" && e.matches.includes("review"))
    .destination("inbox", event => {
      if (event.matches.length) inbox.push(event);
    });
  const decoy = installDecoy({service: "orders", path: "/fixture", extensions});
  function get(url) {
    const response = {
      writeHead(status) { assert.equal(status, 200); },
      end(body) { this.data = JSON.parse(body); },
    };
    decoy({url, method: "GET", headers: {}}, response);
    return response.data;
  }
  const link = get("/fixture").links["x-ledger"];
  assert.equal(get(link).data.batch, "Sample 42");

  // In an app, run this after normal authorization and any Session Guard veto.
  // The application determines review status from trusted state, never the link.
  function exportOrders(onHold) {
    if (extensions.blocked("orders.export", onHold ? ["on-hold"] : [])) return 403;
    return 200; // Stand-in for the real export.
  }
  assert.equal(exportOrders(false), 200);
  assert.equal(exportOrders(true), mode === "enforce" ? 403 : 200);
  assert.ok(await extensions.flush());
  assert.deepEqual(inbox.map(e => e.matches), [["ledger-read"], ["review"]]);
  console.log(mode, inbox[0].type, inbox[1].decision);
}
