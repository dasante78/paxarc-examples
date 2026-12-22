# Distract. Detect. Contain.

[AI Contain](https://paxarc.com/ai-contain/) adds two fictional jobs on the same decoy path. Both examples enable it. The check follows the backup manifest, queues a snapshot restore, checks status twice and collects a synthetic manifest once. No job runs on your infrastructure. The inventory export is covered by the SDK tests.

Both apps connect [AI Detect](https://paxarc.com/ai-detect/) to [SessionGuard](https://github.com/dasante78/paxarc/blob/main/GUARD.md) using a single simulated session. **Loopback only.** Every caller shares one fixture identity. The four fixture operations always return 403. A real app must use its server-side identity and authorization policy. Never copy fixture identities or take labels from a request.

Both examples keep a normal health endpoint. An unlisted machine notice points to a JSON recovery challenge, a finite, fictional service inventory and two fake retrieval tickets. Fictional release notes point to these resources and two unused routes. Both examples enable the optional decoys, puzzle completion alerts and attack timelines. The host serves no game page and never grants access. See the [SDK guide](https://github.com/dasante78/paxarc) for private inventory discovery, alerts and deployment limits.

Clone [the SDK](https://github.com/dasante78/paxarc) as `paxarc` beside this `paxarc-examples` directory. Use the 0.14 adapter API with Python 3.11+ and Node 20+. In each local terminal, from this directory, prepare disposable fixture paths. The two ghost routes in the source are local fixtures only. For deployment, supply unused paths from your own server settings. Keep them distinct from every real API route.

```sh
unset PAXARC_WEBHOOK
unset PAXARC_FIXTURE_MODE
unset PAXARC_FILE_PROBE_ALERTS
export PAXARC_NOTICE_PATH=/fixture-metadata
export PAXARC_PATH=/fixture-only
```

## FastAPI

```sh
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python -m uvicorn fastapi_app:app --host 127.0.0.1 --port 8040 --no-access-log
```

Run `node check.mjs` in a second terminal with the same variables. The decoy paths stay out of OpenAPI.

## Node

```sh
npm ci --ignore-scripts
npm start
```

Run `node check.mjs js` in a second terminal with the same variables. The handler delegates all other paths to the existing application.

## Try all four extension points

After the setup above, stop the example servers. These two scripts run in memory. They send no external notifications. The Python example uses the SDK test dependencies for the in-process client.

```sh
.venv/bin/python -m pip install '../paxarc[test]'
.venv/bin/python extensions.py
node extensions.mjs
```

Each script registers a fictional ledger, matches reads, routes matching events to a local inbox and checks a separate export policy. Observe prints `would_block` and lets the simulated export proceed. Enforce prints `block` and returns 403 for an export under review. Ordinary exports still succeed. A public ledger read alone cannot put a session under review. See [the extension contract](https://github.com/dasante78/paxarc/blob/main/EXTENSIONS.md).

## Check the results

Each check verifies health before and after the exercise. It follows the fictional changelog, checks a retired route with HEAD, GET and POST, follows three Labyrinth records to the fictional backup ticket, submits the ticket twice, makes one valid puzzle move, retries the spent move and submits an unissued access code. Every ticket validation returns 403.

On a fresh server expect 23 linked events. Six visits, five file reads, three inventory reads, one changelog, one retired read, one retired write, one ticket attempt, four job transitions and one puzzle move share a timeline ID. The last includes the latest eight steps. The check stops after one move. Finishing all eight puzzles would emit `paxarc.complete` even without a code submission. Only submission of the issued code triggers `paxarc.canary`. See the [full experiment](https://github.com/dasante78/paxarc/tree/main/experiments).

The files are virtual JSON records. The configuration carries the same powerless marker as the key record. Each read logs `paxarc.file`. The check also makes two HEAD requests to sensitive paths on the local fixture. Both return the host's 404. First run with file probe alerts off. Then set `export PAXARC_FILE_PROBE_ALERTS=1` in the server terminal, restart and repeat the check. Look for one extra `paxarc.file_probe` warning without a timeline. The observer reports the first match and suppresses repeats for 60 seconds.

The check also reads the generated key from the synthetic record. The local `/fixture-protected` route rejects every request with 401. A random invalid key is quiet. Two immediate attempts with the marker produce one separate `paxarc.decoy_key` warning without a timeline. In a real service observe rejected keys only inside your existing authentication failure branch. Never register the marker as a working key. [Key setup and rotation](https://github.com/dasante78/paxarc#decoy-api-keys).

## Verify the grouped alert

The same check sends six POST requests for billing, billing again, export, keys, roles and roles again. The fourth distinct denial produces one `paxarc.permission_probe` warning. Expect the fixed action names, a count of four, a temporary group label and no decoy timeline or raw identifiers. The unrelated 404 stays quiet. Restart between runs to clear the cooldown.

## Verify bulk access

The loopback examples count successful sample report responses using [VolumeMonitor](https://github.com/dasante78/paxarc/blob/main/DETECT.md#successful-exports-and-bulk-reads). The second 14-byte response triggers one `paxarc.bulk_access` record for two reads and 28 bytes. The report still returns 200. In enforce mode the later guard denial produces no additional successful read. The threshold of two is only for this fixture. Use your own server-side account labels and tune limits for your usual traffic.

For multiple processes, see [RedisGuard](https://github.com/dasante78/paxarc/blob/main/SHARED.md) and the [two-runtime test](https://github.com/dasante78/paxarc/blob/main/tests/test_shared.py). The volume counter stays local to each monitor.

## Verify containment

Run the same check on a fresh instance in each mode. The check first requests a protected sample report. It still returns 200 after collection alone. The fourth distinct permission denial within 60 seconds completes the match. Both examples keep the health check and decoy available.

| Fixture mode | Report after match | Extra guard events | Local records with probes off / on |
| --- | --- | --- | --- |
| Default observe | 200 | paxarc.contain_observe | 27 / 28 |
| Enforce | 403 | paxarc.contain_start and paxarc.contain_block | 28 / 29 |

To repeat in enforce mode, set `export PAXARC_FIXTURE_MODE=enforce` in **both** terminals, restart the server and run the check again. The same restriction lasts five minutes. This setting belongs to the local examples. In your app explicitly attach the guard only to authenticated operations and preserve all existing authorization checks.

## Test alerts

With the webhook unset, run `.venv/bin/python -m paxarc test-alert` or `node ../paxarc/test-alert.mjs` from this directory. Each writes one synthetic `paxarc.test` event. No decoy request is necessary. To test a receiver, set `PAXARC_WEBHOOK` in your server environment and add `--require-webhook`. Confirm the matching event ID at your destination. See [the SDK guide](https://github.com/dasante78/paxarc#alerts).

To run only the original challenge in your own application, omit optional features and the fixture route. Keep all discovery paths and optional HTTPS settings in server configuration. Never send real credentials.
