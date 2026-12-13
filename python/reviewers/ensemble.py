"""Run a local classifier and a scheduled-job check on fictional events."""

import asyncio
from statistics import mean

from paxarc import Event, Pipeline, Signal, SignalSchema, Stage

# Each row is (number of records, label). These values are for teaching only.
EXAMPLES = ((4, "normal"), (8, "normal"), (60, "suspicious"), (72, "suspicious"))
FIELDS = SignalSchema((Signal("record_count", "int"), Signal("scheduled", "bool")))


class ReportSize:
    """Fit the average report size for each class and pick the nearest class."""

    def __init__(self, examples):
        self.centers = {
            label: mean(count for count, target in examples if target == label)
            for label in ("normal", "suspicious")
        }

    def analyze(self, signals, prompt):
        count = signals.get("record_count")
        if count is None or count < 0:
            return "uncertain"
        distance = {label: abs(count - size) for label, size in self.centers.items()}
        if distance["normal"] == distance["suspicious"]:
            return "uncertain"
        return min(distance, key=distance.get)


class JobSchedule:
    def analyze(self, signals, prompt):
        if "scheduled" not in signals:
            return "uncertain"
        return "normal" if signals["scheduled"] else "suspicious"


def make_pipeline(strategy="cascade", max_calls=2):
    return Pipeline(
        (
            Stage("1", "report_size", ReportSize(EXAMPLES)),
            Stage(
                "1.5",
                "scheduler",
                JobSchedule(),
                when="flagged" if strategy == "cascade" else "always",
            ),
        ),
        strategy=strategy,
        max_calls=max_calls,
        timeout=1,
    )


async def inspect(pipeline, records, scheduled):
    event = Event(1, "fictional", "*", 200, 1, 0, "normal", "allow")
    return await pipeline.run(
        event, schema=FIELDS, values={"record_count": records, "scheduled": scheduled}
    )


async def main():
    for strategy in ("cascade", "parallel"):
        pipeline = make_pipeline(strategy)
        for records, scheduled in ((8, True), (65, False), (65, True)):
            results = await inspect(pipeline, records, scheduled)
            print(
                strategy,
                records,
                "scheduled" if scheduled else "unscheduled",
                ", ".join(f"{f.source}={f.label}" for f in results),
            )


if __name__ == "__main__":
    asyncio.run(main())
