import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "streamlit"))
from data_access.demo_provider import DemoProvider


def test_demo_edges():
    provider = DemoProvider()
    fights = provider.read("vw_fight_overview")
    perf = provider.read("vw_fighter_performance")
    assert len(perf) == 2 * len(fights)
    assert set(perf.outcome) == {"win", "loss", "draw", "no_contest"}
    assert fights.fight_duration_seconds.isna().sum() == 1
    assert (fights.fight_duration_seconds == 0).sum() == 1
    assert perf.total_sig_landed.isna().sum() == 2
    summary = provider.read("vw_fighter_summary")
    assert summary.fighter_name.duplicated().any()
    assert summary.fighter_name.isna().any()
    assert summary.td_accuracy_pct.isna().all()
    pd.testing.assert_frame_equal(fights, DemoProvider().read("vw_fight_overview"))
