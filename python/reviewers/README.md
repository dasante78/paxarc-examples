# Combine your own ML model with another reviewer

The [runnable example](ensemble.py) fits a tiny classifier on four fictional report sizes and pairs it with a schedule check. Both checks run locally, after a fictional 200 response. No network access, model download, credentials or special hardware are needed once the Python setup is complete.

## Run the example

From the [repository root](../../README.md), use Python 3.11+ and Git.

```sh
python3 -m venv .venv
. .venv/bin/activate
python -m pip install -r requirements.txt
python -m python.reviewers.ensemble
python -m pytest -q tests/test_reviewers.py
```

## Read the output

| Fictional report | Size reviewer | Schedule reviewer in cascade mode |
| --- | --- | --- |
| 8 rows, scheduled | Normal | Skipped |
| 65 rows, unscheduled | Suspicious | Suspicious |
| 65 rows, scheduled | Suspicious | Normal |

The final report shows why preserving individual findings matters. An unusually large job can still be scheduled. Both reviewers report their own judgments. Neither can change the original response.

## Replace the example model

`ReportSize` calculates the average size of each labeled group. When a report arrives it selects the closest average. It returns `uncertain` for a tie or missing value. Four invented rows illustrate the callback contract. They are insufficient for real decisions.

Use a synchronous `analyze(signals, prompt)` method that returns `normal`, `suspicious` or `uncertain`. Load your trained model once and perform inference inside this method. The signal schema gives `record_count` and `scheduled` local permission only. Keep sensitive fields outside these signals.

```python
from paxarc import Pipeline, Stage
from python.reviewers.ensemble import EXAMPLES, JobSchedule, ReportSize

pipeline = Pipeline(
    (
        Stage("1", "report_size", ReportSize(EXAMPLES)),
        Stage("1.5", "scheduler", JobSchedule(), when="flagged"),
    ),
    strategy="cascade",
    max_calls=2,
    timeout=1,
)
```

In cascade mode, the second stage with `when="flagged"` runs when the guard or an earlier check found a concern. The parallel example uses `when="always"` because a parallel stage cannot depend on another stage’s future result. The per-event call limit can skip a stage. The timeout bounds the wait for a result.

Next, use [FastAPI’s review example](../fastapi/README.md#review-a-successful-report) to connect a live application to a queue. Supply both trusted fields from application code before choosing these stages. Combine selected findings with business context before changing a policy.
