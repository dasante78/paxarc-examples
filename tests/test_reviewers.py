import asyncio

from python.reviewers.ensemble import (
    EXAMPLES,
    FIELDS,
    ReportSize,
    inspect,
    make_pipeline,
)


def labels(records, scheduled, **options):
    findings = asyncio.run(inspect(make_pipeline(**options), records, scheduled))
    return [finding.label for finding in findings]


def test_signals_stay_local():
    values = {"record_count": 65, "scheduled": True}
    assert FIELDS.project(values, "local") == values
    assert not FIELDS.project(values, "remote")
    assert not FIELDS.project(values, "log")


def test_classifier_abstains_for_missing_or_ambiguous_values():
    model = ReportSize(EXAMPLES)
    assert model.analyze({}, "") == "uncertain"
    assert model.analyze({"record_count": 36}, "") == "uncertain"


def test_cascade_skips_routine_events_and_shows_disagreement():
    assert labels(8, True) == ["normal", "normal", "skipped"]
    assert labels(65, False) == ["normal", "suspicious", "suspicious"]
    assert labels(65, True) == ["normal", "suspicious", "normal"]


def test_parallel_and_call_budget():
    assert labels(8, True, strategy="parallel") == ["normal", "normal", "normal"]
    assert labels(65, False, max_calls=1) == ["normal", "suspicious", "skipped"]
