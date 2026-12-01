"""Presentation-only quality indicators from official view counts."""


def percentage(part, total):
    return None if total == 0 else 100 * part / total


def classification_counts(weights):
    return weights.groupby("classification_status", dropna=False)["fights"].sum()


def quality_issues(fights, issue):
    flags = {
        "Missing statistics": ("fight_stats_available", False),
        "Unresolved duration": ("duration_unresolved", True),
        "All fight statistics zero": ("all_fight_stats_zero", True),
    }
    column, value = flags[issue]
    return fights.loc[fights[column].eq(value).fillna(False)].copy()


def consistency_checks(row, fights, weights):
    return {
        "Statistics partition": row["fights_with_stats"] + row["fights_without_stats"]
        == row["fights"],
        "Participation partition": row["participating_fighters"]
        + row["fighters_without_participation"]
        == row["fighters"],
        "Fight overview count": len(fights) == row["fights"],
        "Weight-class fight count": weights["fights"].sum() == row["fights"],
        "Available statistics count": len(
            fights.loc[fights["fight_stats_available"].fillna(False)]
        )
        == row["fights_with_stats"],
        "Unresolved duration count": len(quality_issues(fights, "Unresolved duration"))
        == row["duration_unresolved_fights"],
    }
