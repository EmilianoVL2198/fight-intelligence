import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "streamlit"))
from components.fighter_metrics import (
    display_value,
    fighter_labels,
    head_to_head,
    select_summary,
)
from data_access.demo_provider import DemoProvider


def test_labels():
    labels = fighter_labels(DemoProvider().read("vw_fighter_summary"))
    assert labels["A"] != labels["B"]
    assert "Unknown fighter" in labels["C"]


def test_missing_value():
    assert display_value(pd.NA) == "N/A"
    assert display_value(0) == "0.0"


def test_scope():
    provider = DemoProvider()
    overall = provider.read("vw_fighter_summary")
    divisions = provider.read("vw_fighter_division_summary")
    assert select_summary(overall, divisions, "A").iloc[0]["fights"] == 2
    assert select_summary(overall, divisions, "A", "Demo Unknown").empty


def test_head_to_head():
    frame = DemoProvider().read("vw_fight_overview")
    assert len(head_to_head(frame, "A", "B")) == 1
    assert len(head_to_head(frame, "B", "A")) == 1
