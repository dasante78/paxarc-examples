# Give an assistant permission to share one case

A support rep approves sending one case to billing. Can their assistant send it to sales? What if the rep reads a case individually and then exports two more? This FastAPI app checks the precise action before it shares a case, returns records or dispatches a paid operation.

## Run the example

From the [examples checkout](../../README.md), use Python 3.11 or newer on a POSIX machine. Skip the environment setup if you already installed the pinned requirements.

```sh
python3 -m venv .venv
. .venv/bin/activate
python -m pip install -r requirements.txt
python -m apps.actions
python -m pytest -q tests/test_actions.py
```

The [walkthrough](__main__.py) runs entirely in process with an invented support desk, a temporary SQLite database and a simulated model. It needs no credentials, external model or listening server.

| Action in the walkthrough | Result | Why |
| --- | --- | --- |
| Open another workspace’s case | 403 | The app checks membership first |
| Read one case, then export two records | 200, 200 | Both endpoints draw from one allowance |
| Read another record | 429 | Three records have already left |
| Use billing’s approval for sales | 403 | The recipient differs |
| Share the approved case with billing | 200 | The assistant and owner match the grant |
| Repeat that share | 403 | The grant was consumed |
| Request three drafts | 200, 200, 429 | The third reservation exceeds the token limit |

## Follow the decision

1. [Sessions](../identity.py) provides the verified workspace and account. The test harness alone issues identities. The request guard installed by `protect` can reject a burst before a handler runs.
2. [The application](app.py) checks access to each team-owned case and distinguishes the assistant from its human owner. The assistant has no general read, export or model permission. These restrictions still apply when the request guard is in Preview.
3. Each handler reserves against the relevant `ActionGate` budget before returning data or executing the operation. A denial ends the request. A failed reservation due to unavailable storage returns 503. All three budgets use a rolling hour.

### One allowance across reads and exports

The `data` group allows three records, two distinct case snapshots and 180 serialized JSON bytes per account. The entire workspace can receive four records. A repeated case counts again toward records and bytes. The example serializes small responses in memory to measure them before release. Cover every route and queue worker that releases the same data. For large responses, reserve before each page or enforce an upper bound before starting a stream.

### One approval for one internal handoff

The owner approves a specific workspace, account, assistant, operation, immutable case version and recipient. Only the trusted harness can call `approve_share`. The ticket lasts 60 seconds and permits one successful reservation. The application also checks current permissions and the list of allowed internal teams. A list in memory stands in for an actual assignment to another team in the same workspace. No case contents leave through this tool.

Use an independent confirmation channel in your app. Authenticate each delegated identity separately if you have multiple assistants. Protect tickets and receipts from logs, prompts and analytics. Recheck authorization at execution time for queued jobs. A single-use ticket cannot guarantee delivery if a downstream service fails. Use an idempotent dispatch mechanism. The gate constrains what a tool can do, regardless of why the assistant asked to use it. It does not inspect prompts.

### Reserve first, then settle actual use

The `model` budget allows 12 tokens per account and 32 fictional cost units across the workspace. Each draft reserves at most eight tokens at two units per token. The simulated provider uses four tokens, so settlement returns four tokens and eight units to the allowance. The next request fits. After two drafts the account has four tokens left, too few to reserve another eight.

For a real provider, enforce the maximum on the actual request and include every billable component in the reservation. Settle from verified usage. When the outcome is unknown, keep the full reservation and investigate before retrying. A call made directly to the provider bypasses this application.

The [tests](../../tests/test_actions.py) also check tenant isolation, restart behavior, unknown provider outcomes, unavailable storage and interaction with the outer request guard. For optional model review before the handler, see the [inline export lesson](../documents/README.md#compare-an-inline-decision).

## Review account activity before the export

Pass a trusted local reviewer to `Desk(path, reviewer=reviewer)`. This optional check runs in shadow by default. The [review test](../../tests/test_actions.py) reads one case, restarts the app, then evaluates a two-record export under the same account. A teaching reviewer uses the prior record count across routes and a verified job schedule. It receives no case contents, tickets or recipient names.

With `shadow=False` the reviewer throttles the unscheduled export and leaves room for the scheduled job. In shadow, the first export proceeds and the next job hits the hard limit even when the reviewer calls it normal. Close `desk.review` at shutdown when enabled. Use your own validated reviewer and check unusual but legitimate activity before turning on enforcement. This example illustrates control flow without measuring detection accuracy.
