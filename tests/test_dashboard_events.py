import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "streamlit"))
from components.event_filters import event_fights, filter_events
from data_access.demo_provider import DemoProvider


def test_event_dates_inclusive():
    frame = DemoProvider().read("vw_event_summary")
    assert len(filter_events(frame, "2025-01-02", "2025-01-03")) == 2
    assert filter_events(frame, "2026-01-01", "2026-01-02").empty


def test_event_drilldown():
    frame = DemoProvider().read("vw_fight_overview")
    assert len(event_fights(frame, "event-1")) == 1
    assert event_fights(frame, "missing").empty
