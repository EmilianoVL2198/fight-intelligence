"""Rank official summary rows without recomputing sporting rates."""

from components.fighter_metrics import METRICS

RANK_METRICS = {"wins": "Wins", **METRICS}


def rank_fighters(frame, metric, min_fights=1, min_stats=0, limit=20):
    if metric not in RANK_METRICS:
        raise ValueError("Unknown ranking metric")
    eligible = frame.loc[
        frame["fights"].ge(min_fights)
        & frame["stats_fights"].ge(min_stats)
        & frame[metric].notna()
    ]
    return (
        eligible.sort_values([metric, "fighter_id"], ascending=[metric == "sapm", True])
        .head(limit)
        .copy()
    )
