"""Small deterministic synthetic fixtures, not production metrics."""

from .contract import make_frame


def build_demo():
    names = {"A": "Demo Alpha", "B": "Demo Alpha", "C": None}
    fights = []
    performances = []
    for i, (red, blue, result, winner, duration, available, zero) in enumerate(
        [
            ("A", "B", "win", "A", 60, True, False),
            ("A", "C", "draw", None, 0, False, True),
            ("B", "C", "no_contest", None, None, False, False),
        ],
        1,
    ):
        date = f"2025-01-0{i}"
        category = "Lightweight" if i < 3 else "Demo Unknown"
        classification = "exact" if i < 3 else "unresolved"
        division = category if i < 3 else None
        common = {
            "fight_id": f"demo-{i}",
            "event_id": f"event-{i}",
            "event_date": date,
            "event_name": f"Demo Event {i}",
            "weight_class": category,
            "division": division,
            "classification_status": classification,
            "result_status": result,
            "method": "KO/TKO" if i == 1 else None,
            "title_fight": False,
            "fight_duration_seconds": duration,
            "duration_unresolved": duration is None,
            "fight_stats_available": available,
            "all_fight_stats_zero": zero,
            "year": 2025,
        }
        fights.append(
            dict(
                common,
                r_fighter_id=red,
                b_fighter_id=blue,
                winner_id=winner,
                r_fighter_name=names[red],
                b_fighter_name=names[blue],
                winner_name=names.get(winner),
                quarter=1,
                month=1,
                day=i,
                row_hash=f"{i:064x}",
                rounds_fought=1 if i == 1 else 0,
                finish_time_seconds=duration,
            )
        )
        for corner, fighter, opponent in [("red", red, blue), ("blue", blue, red)]:
            outcome = (
                result if result != "win" else ("win" if fighter == winner else "loss")
            )
            row = dict(
                common,
                fighter_id=fighter,
                opponent_id=opponent,
                corner=corner,
                outcome=outcome,
                fighter_name=names[fighter],
                opponent_name=names[opponent],
                row_hash=f"{i:064x}",
            )
            from .contract import SCHEMAS

            for col in SCHEMAS["vw_fighter_performance"]:
                if col.startswith(("total_", "opponent_total_")):
                    row[col] = 0 if i < 3 else None
            if i == 1:
                own, rival = (10, 5) if corner == "red" else (5, 10)
                for prefix, value in [("total_", own), ("opponent_total_", rival)]:
                    for suffix in [
                        "sig_landed",
                        "sig_atmp",
                        "total_str_landed",
                        "total_str_atmp",
                        "sig_str_landed_head",
                        "sig_str_atmp_head",
                        "sig_str_landed_distance",
                        "sig_str_atmp_distance",
                    ]:
                        row[prefix + suffix] = value
            performances.append(row)

    # Explicit expected summary fixtures; never calculate business rates in UI.
    def summary(fid, fights, wins, losses, draws, nc, stats, win_pct):
        return {
            "fighter_id": fid,
            "fighter_name": names[fid],
            "fights": fights,
            "wins": wins,
            "losses": losses,
            "draws": draws,
            "no_contests": nc,
            "stats_fights": stats,
            "timed_stats_fights": stats,
            "win_pct": win_pct,
            "finish_win_pct": 100.0 if wins else None,
            "sig_str_accuracy_pct": 100.0 if stats else None,
            "sig_str_defense_pct": 0.0 if stats else None,
            "slpm": {"A": 10.0, "B": 5.0}.get(fid) if stats else None,
            "sapm": {"A": 5.0, "B": 10.0}.get(fid) if stats else None,
            "td_per_15": 0.0 if stats else None,
            "sub_attempts_per_15": 0.0 if stats else None,
            "control_pct": 0.0 if stats else None,
        }

    summaries = [
        summary("A", 2, 1, 0, 1, 0, 1, 50.0),
        summary("B", 2, 0, 1, 0, 1, 1, 0.0),
        summary("C", 2, 0, 0, 1, 1, 0, 0.0),
    ]
    divisions = []
    for row in [
        summaries[0],
        summary("B", 1, 0, 1, 0, 0, 1, 0.0),
        summary("C", 1, 0, 0, 1, 0, 0, 0.0),
    ]:
        divisions.append(
            dict(
                row,
                weight_class="Lightweight",
                division="Lightweight",
                classification_status="exact",
            )
        )
    for fid in ["B", "C"]:
        divisions.append(
            dict(
                summary(fid, 1, 0, 0, 0, 1, 0, None),
                weight_class="Demo Unknown",
                division=None,
                classification_status="unresolved",
            )
        )
    events = [
        {
            "event_id": f"event-{i}",
            "event_name": f"Demo Event {i}",
            "event_date": f"2025-01-0{i}",
            "fights": 1,
            "decisive_fights": int(i == 1),
            "draws": int(i == 2),
            "no_contests": int(i == 3),
            "fights_with_stats": int(i == 1),
            "title_fights": 0,
        }
        for i in range(1, 4)
    ]
    weights = [
        {
            "weight_class": "Lightweight",
            "division": "Lightweight",
            "classification_status": "exact",
            "fights": 2,
            "decisive_fights": 1,
            "draws": 1,
            "no_contests": 0,
            "fights_with_stats": 1,
            "title_fights": 0,
        },
        {
            "weight_class": "Demo Unknown",
            "division": None,
            "classification_status": "unresolved",
            "fights": 1,
            "decisive_fights": 0,
            "draws": 0,
            "no_contests": 1,
            "fights_with_stats": 0,
            "title_fights": 0,
        },
    ]
    quality = [
        {
            "fights": 3,
            "fighters": 4,
            "participating_fighters": 3,
            "fighters_without_participation": 1,
            "fights_with_stats": 1,
            "fights_without_stats": 2,
            "duration_unresolved_fights": 1,
            "fighters_all_career_stats_zero": 1,
        }
    ]
    rows = [fights, performances, summaries, divisions, events, weights, quality]
    from .contract import SCHEMAS

    return {view: make_frame(view, data) for view, data in zip(SCHEMAS, rows)}
