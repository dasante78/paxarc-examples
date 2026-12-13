# Approve and reverse a temporary export hold

From the [examples checkout](../README.md#try-fastapi-in-two-terminals), install the Python requirements and activate the virtual environment. Stop any earlier demo. No model credentials are needed.

## Run the full example

```sh
python -m adaptive.walkthrough
```

[The walkthrough](walkthrough.py) runs FastAPI in process with a temporary private database. A local scoring function uses a fictional scheduling signal. The first export returns 200. Its review creates a pending incident. The script simulates an operator inspecting the impact and approving a hold. The next export returns 429 for Alice. Bob’s export and the health check still return 200. Rollback restores Alice’s access. The score is a teaching aid.

## Make the decision yourself

[The interactive app](app.py) uses a simple trigger instead. Two successful exports by the same fictional account within a minute open a proposal. Start with a fresh directory. Run both terminals from the repository root with the same virtual environment and settings.

```sh
export PAXARC_HOME="$PWD/.paxarc"
paxarc setup --mode protect --threshold 2 --ttl 300
paxarc doctor
python -m uvicorn adaptive.app:app --host 127.0.0.1 --port 8040 --no-proxy-headers
```

In the second terminal, run these commands within one minute.

```sh
. .venv/bin/activate
export PAXARC_HOME="$PWD/.paxarc"
curl -i http://127.0.0.1:8040/export
curl -i http://127.0.0.1:8040/export
paxarc incidents
paxarc preview 1
```

Both responses should be 200. Check the proposal before approving. This example assumes incident 1 and `current_version` 0. Always substitute the actual ID and current version. If the version changes, review the new state first.

```sh
paxarc approve 1 --version 0
curl -i http://127.0.0.1:8040/export
curl -i http://127.0.0.1:8040/health
paxarc preview 1
```

Expect 429 with a retry time on the export and 200 on health. Within five minutes, undo the hold using the new version.

```sh
paxarc rollback 1 --version 1
curl -i http://127.0.0.1:8040/export
paxarc history
paxarc investigate --format html > "$PAXARC_HOME/report.html"
```

Expect 200 again. Open the private HTML report locally. Stop the server with Ctrl+C. To repeat with fresh state, choose a new private `PAXARC_HOME` in both terminals. Setup preserves an existing database.

Use fictional data only. The fixed identity is for this local lesson. In an application, derive scope from authenticated server state, authorize each export independently and keep the store private. A hold affects subsequent requests and cannot withdraw the first two responses. See [operating guidance](https://github.com/dasante78/paxarc/blob/main/docs/operations.md).
