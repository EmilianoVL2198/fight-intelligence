import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "streamlit"))
from components.quality_metrics import (
    classification_counts,
    consistency_checks,
    percentage,
    quality_issues,
)
from data_access.demo_provider import DemoProvider


def test_percentage():
    assert percentage(1, 3) == 100 / 3
    assert percentage(0, 3) == 0
    assert percentage(0, 0) is None


def test_classification():
    counts = classification_counts(DemoProvider().read("vw_weight_class_summary"))
    assert counts.to_dict() == {"exact": 2, "unresolved": 1}


def test_issues():
    fights = DemoProvider().read("vw_fight_overview")
    assert len(quality_issues(fights, "Missing statistics")) == 2
    assert len(quality_issues(fights, "Unresolved duration")) == 1
    assert len(quality_issues(fights, "All fight statistics zero")) == 1


def test_consistency():
    p = DemoProvider()
    row = p.read("vw_data_quality").iloc[0]
    fights = p.read("vw_fight_overview")
    weights = p.read("vw_weight_class_summary")
    assert all(consistency_checks(row, fights, weights).values())
    assert not consistency_checks(row, fights.iloc[:1], weights)["Fight overview count"]
