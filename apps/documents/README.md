# Protect documents and delegated exports with FastAPI

A reader at Cobalt can open their own team’s design notes. A delegated assistant has a separate identity with permission to export reports. One export job is on the schedule. A second job requests an equally large batch outside the schedule. The app must first verify permissions, then decide how to handle that unusual activity.

These are **in-process HTTP examples**. They use FastAPI, an ephemeral test identity service and a private SQLite database. The default runs have no server port, external provider or credential requirement.

## Run the after-response lesson

Start in the [examples checkout](../../README.md) with Python 3.11+ on a POSIX machine. If you already installed the requirements, use the activated environment and skip to the final command.

```sh
python3 -m venv .venv
. .venv/bin/activate
python -m pip install -r requirements.txt
python -m apps.documents
```

Follow the [application](app.py) and [scenario](__main__.py).

| Request | Expected response | Decision |
| --- | --- | --- |
| Reader opens a Cobalt document | 200 | Verified membership |
| Reader opens an Amber document | 403 | The app denies the other workspace |
| Reader requests an export | 403 | The app supplies an explicit denial |
| Assistant exports 64 titles outside the schedule | 200 | The export completed before review |
| Assistant repeats after approval | 429 | A scoped hold stops the handler |
| Authorized daily job exports the same 64 titles | 200 | Different principal and a trusted schedule |
| Assistant repeats after rollback | 200 | The operator ended the hold |

The size classifier sees two large jobs. Only the unscheduled one also triggers the scheduler check. The script asks for a temporary hold when both checks agree, previews how many earlier successes it would affect, then simulates approval. In an application, investigate with an independent operator before approving. A hold cannot retrieve the first export.

## Compare an inline decision

```sh
python -m apps.documents.inline
```

[The inline example](inline.py) checks the **same account** across multiple server-assigned jobs. Three successful scheduled exports of 6, 8 and 7 records form a short demonstration history. When a 64-record job arrives, the local score returns uncertain for the volume change. A second reviewer checks the trusted schedule.

| Mode | 64 records, unscheduled | 64 records, scheduled |
| --- | --- | --- |
| Shadow | 200 with a flag | 200 |
| Enforce | 429 before the handler | 200 |

Each mode starts with fresh state. The test confirms the reader still gets 403 before a model call. The app supplies a bounded local scorer for teaching. Replace it with a validated predictor. The 250 ms timeout and 20-call allowance are examples. Check false alarms on your own workload before enabling enforcement. A 429 here is the live decision for that request. The earlier lesson demonstrates a persisted hold.

## Make the approval decision yourself

For an interactive exercise, start with a new directory and use the same activated examples environment in two terminals. In the first terminal run

```sh
python -m apps.documents --keep .paxarc --manual
```

Wait for the first prompt. In the second terminal open the dashboard on that private workspace.

```sh
paxarc dashboard --home .paxarc
```

Preview incident 1 and check the affected request. Approve a full hold, then press Enter in the first terminal to try the next two exports. Verify that only the delegated assistant receives a 429. Roll back the hold in the dashboard before its two-minute expiry. Press Enter again to verify 200. The script leaves the decision to you. Stop the dashboard with Ctrl+C.

## Investigate the two jobs locally

To inspect the first lesson after the process stops, run it again with a **new** private directory in the examples checkout. The following shell block scopes the settings to this demo. Keep other Paxarc settings and provider credentials out of this terminal.

```sh
(
  unset PAXARC_MODE PAXARC_MODEL PAXARC_PROVIDER
  export PAXARC_HOME="$PWD/.paxarc"
  python -m apps.documents --keep "$PAXARC_HOME" &&
  paxarc doctor &&
  paxarc history &&
  paxarc supervise --once --propose &&
  paxarc analyses &&
  paxarc investigate --format markdown &&
  paxarc dashboard
)
```

The demo refuses to reuse an existing directory. For another run, set `PAXARC_HOME` inside the block to a new private path outside source control. Follow the local dashboard instructions in the terminal and press Ctrl+C when finished.

The history shows proposal, approval and rollback. The supervisor reviews grouped activity with the built-in statistical reviewer. It sees counts, timing and outcomes. It lacks the in-process scheduler signal, so its assessment can differ from the first lesson. Running the same poll again with no new events should review zero additional groups. The database persists until you remove it.

## Adapt this to your service

1. Replace [the test session directory](../identity.py) with authenticated outer middleware. Populate server-verified workspace, account and job state before Paxarc runs. Avoid trusting identity or queue metadata supplied by callers.
2. Check workspace membership and delegation within each handler, including in Preview. Identify an agent by its authenticated application identity. These examples make no inference about a caller’s identity from traffic.
3. Declare a stable operation name for every covered export route. The demonstration shares one scope across sessions for the same tenant, actor and operation. Explicitly map any additional methods or aliases.
4. Project only approved aggregates to the reviewers. This lesson opts into local event logging for the schedule flag and record count. Do not add document contents, identity headers or session values to signals.
5. Replace the short-lived example queue with a monitored worker for persistent processing. Keep the operator interface separate from your public application. The teaching scripts use a temporary database unless given `--keep`.

Run `python -m pytest -q tests/test_applications.py` to check permissions, live decisions and retained history. See [local language model review](../../python/fastapi/README.md#review-a-successful-report), [operator approval](../../adaptive/README.md) and [container setup](../../README.md#run-fastapi-with-docker).
