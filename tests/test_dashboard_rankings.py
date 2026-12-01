import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "streamlit"))
from components.ranking_metrics import rank_fighters
from data_access.demo_provider import DemoProvider


def test_rank_nulls_and_direction():
    frame = DemoProvider().read("vw_fighter_summary")
    assert rank_fighters(frame, "sapm")["fighter_id"].tolist() == ["A", "B"]
    assert rank_fighters(frame, "slpm")["fighter_id"].tolist() == ["A", "B"]
    assert rank_fighters(frame, "finish_win_pct")["fighter_id"].tolist() == ["A"]


def test_rank_thresholds():
    frame = DemoProvider().read("vw_fighter_summary")
    assert rank_fighters(frame, "win_pct", min_fights=3).empty
    assert rank_fighters(frame, "win_pct", min_stats=1)["fighter_id"].tolist() == [
        "A",
        "B",
    ]


def test_rank_ties_and_limit():
    frame = DemoProvider().read("vw_fighter_summary")
    assert rank_fighters(frame, "win_pct", limit=2)["fighter_id"].tolist() == ["A", "B"]
    assert rank_fighters(frame, "win_pct")["fighter_id"].tolist() == ["A", "B", "C"]
