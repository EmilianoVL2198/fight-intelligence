"""Presentation helpers for official fighter summaries."""

import pandas as pd

METRICS = {
    "win_pct": "Win rate (%)",
    "finish_win_pct": "Finish win rate (%)",
    "sig_str_accuracy_pct": "Striking accuracy (%)",
    "sig_str_defense_pct": "Striking defense (%)",
    "td_accuracy_pct": "Takedown accuracy (%)",
    "td_defense_pct": "Takedown defense (%)",
    "slpm": "Strikes landed/min",
    "sapm": "Strikes absorbed/min",
    "td_per_15": "Takedowns/15 min",
    "sub_attempts_per_15": "Submission attempts/15 min",
    "control_pct": "Control (%)",
}


def fighter_labels(frame):
    return {
        row.fighter_id: f"{row.fighter_name if pd.notna(row.fighter_name) else 'Unknown fighter'} [{row.fighter_id}]"
        for row in frame.itertuples()
    }


def display_value(value):
    return "N/A" if pd.isna(value) else f"{value:.1f}"


def select_summary(overall, divisions, fighter_id, category=None):
    frame = (
        overall
        if category is None
        else divisions.loc[divisions["weight_class"].eq(category)]
    )
    return frame.loc[frame["fighter_id"].eq(fighter_id)]


def head_to_head(frame, first, second):
    red, blue = frame["r_fighter_id"], frame["b_fighter_id"]
    return frame.loc[
        (red.eq(first) & blue.eq(second)) | (red.eq(second) & blue.eq(first))
    ].sort_values("event_date", ascending=False)
