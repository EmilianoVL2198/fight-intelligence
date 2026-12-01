import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "streamlit"))
from components.filters import filter_fights
from components.metrics import fight_counts
from data_access.demo_provider import DemoProvider


def test_inclusive_dates():
    frame = DemoProvider().read("vw_fight_overview")
    result = filter_fights(frame, "2025-01-01", "2025-01-02", ["Lightweight"])
    assert len(result) == 2
    assert fight_counts(result)["Participating fighters"] == 3


def test_empty_categories():
    frame = DemoProvider().read("vw_fight_overview")
    result = filter_fights(frame, "2025-01-01", "2025-01-03", [])
    assert result.empty
    assert fight_counts(result)["Fights"] == 0


def test_unknown_category():
    frame = DemoProvider().read("vw_fight_overview")
    result = filter_fights(frame, "2025-01-01", "2025-01-03", ["Demo Unknown"])
    assert len(result) == 1
    assert fight_counts(result)["Fights with stats"] == 0
