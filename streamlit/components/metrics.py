"""Descriptive counts, not fighter performance rates."""


def fight_counts(frame):
    return {
        "Fights": len(frame),
        "Events": frame["event_id"].nunique(),
        "Participating fighters": len(
            set(frame["r_fighter_id"].dropna()) | set(frame["b_fighter_id"].dropna())
        ),
        "Fights with stats": int(frame["fight_stats_available"].fillna(False).sum()),
    }
