import { test } from "node:test";
import { run } from "../apps/sessions/demo.js";

test("sign-in shadow leaves the handler in control", () => run(true));
test("sign-in throttle leaves another session unaffected", () => run(false));
