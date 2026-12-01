"""Display formatting must preserve analytical data."""

import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "streamlit"))
from components.presentation import format_table, status_color


def test_display_dates_and_nulls():
    source = pd.DataFrame(
        {
            "event_date": [pd.Timestamp("2025-01-01")],
            "fighter_id": ["A"],
            "method": [None],
            "rate": [float("nan")],
        }
    )
    table = format_table(source)
    assert table.loc[0, "Date"] == "2025-01-01"
    assert table.loc[0, "Fighter ID"] == "A"
    assert table.loc[0, "method"] == "N/A"
    assert pd.isna(table.loc[0, "rate"])
    assert source.loc[0, "method"] is None


def test_status_colors():
    assert "#22C55E" in status_color("PASS")
    assert "#EF4444" in status_color("FAIL")
    assert status_color("unknown") == ""
