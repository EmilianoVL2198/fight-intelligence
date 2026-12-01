"""Analytical views defined by SERVING contract v1.1."""
import duckdb

DETAIL = """
CREATE OR REPLACE VIEW vw_fight_overview AS
SELECT f.*, e.event_name, e.event_location, w.division,
       w.classification_status, d.year, d.quarter, d.month, d.day,
       r.fighter_name AS r_fighter_name, b.fighter_name AS b_fighter_name,
       v.fighter_name AS winner_name
FROM fact_fight f
JOIN dim_event e ON e.event_id = f.event_id
JOIN dim_weight_class w ON w.weight_class = f.weight_class
JOIN dim_date d ON d.event_date = f.event_date
JOIN dim_fighter r ON r.fighter_id = f.r_fighter_id
JOIN dim_fighter b ON b.fighter_id = f.b_fighter_id
LEFT JOIN dim_fighter v ON v.fighter_id = f.winner_id;
CREATE OR REPLACE VIEW vw_fighter_performance AS
SELECT p.*, f.event_id, f.event_date, f.event_name, f.weight_class,
       f.division, f.classification_status, f.method, f.result_status,
       f.title_fight, f.fight_duration_seconds, f.duration_unresolved,
       f.fight_stats_available, f.all_fight_stats_zero, f.year,
       a.fighter_name, b.fighter_name AS opponent_name
FROM fact_fighter_performance p
JOIN vw_fight_overview f ON f.fight_id = p.fight_id
JOIN dim_fighter a ON a.fighter_id = p.fighter_id
JOIN dim_fighter b ON b.fighter_id = p.opponent_id;
"""
STATS = 'fight_stats_available'
TIMED = 'fight_stats_available AND NOT duration_unresolved AND fight_duration_seconds > 0'


def _sum(column: str, predicate: str) -> str:
    return f'SUM({column}) FILTER (WHERE {predicate})'


def _rate(numerator: str, denominator: str, scale: int, predicate: str,
          defense: bool = False) -> str:
    ratio = f'({_sum(numerator, predicate)} / NULLIF({_sum(denominator, predicate)}, 0))'
    if defense:
        ratio = f'(1 - {ratio})'
    return f'CAST({scale} * {ratio} AS DOUBLE)'


METRICS = [
    'COUNT(*) AS fights',
    *[f"COUNT(*) FILTER (WHERE outcome = '{outcome}') AS {name}"
      for outcome, name in [('win', 'wins'), ('loss', 'losses'),
                            ('draw', 'draws'), ('no_contest', 'no_contests')]],
    f'COUNT(*) FILTER (WHERE {STATS}) AS stats_fights',
    f'COUNT(*) FILTER (WHERE {TIMED}) AS timed_stats_fights',
    ("100.0 * COUNT(*) FILTER (WHERE outcome = 'win') / "
    "NULLIF(COUNT(*) FILTER (WHERE outcome <> 'no_contest'), 0) AS win_pct"),
    *[f'{_rate(n, d, s, p, defense)} AS {name}' for name, n, d, s, p, defense in [
        ('sig_str_accuracy_pct', 'total_sig_landed', 'total_sig_atmp', 100, STATS, False),
        ('sig_str_defense_pct', 'opponent_total_sig_landed', 'opponent_total_sig_atmp',
         100, STATS, True),
        ('slpm', 'total_sig_landed', 'fight_duration_seconds', 60, TIMED, False),
        ('sapm', 'opponent_total_sig_landed', 'fight_duration_seconds', 60, TIMED, False),
        ('td_accuracy_pct', 'total_td_success', 'total_td_atmp', 100, STATS, False),
        ('td_defense_pct', 'opponent_total_td_success', 'opponent_total_td_atmp',
         100, STATS, True),
        ('td_per_15', 'total_td_success', 'fight_duration_seconds', 900, TIMED, False),
        ('sub_attempts_per_15', 'total_sub_att', 'fight_duration_seconds', 900, TIMED, False),
        ('control_pct', 'total_ctrl_seconds', 'fight_duration_seconds', 100, TIMED, False),
    ]],
    ("100.0 * COUNT(*) FILTER (WHERE outcome = 'win' AND method IN "
    "('KO/TKO', 'TKO - Doctor''s Stoppage', 'Submission')) / "
    "NULLIF(COUNT(*) FILTER (WHERE outcome = 'win'), 0) AS finish_win_pct"),
]
COUNTS = """COUNT(*) AS fights,
COUNT(*) FILTER (WHERE result_status = 'win') AS decisive_fights,
COUNT(*) FILTER (WHERE result_status = 'draw') AS draws,
COUNT(*) FILTER (WHERE result_status = 'no_contest') AS no_contests,
COUNT(*) FILTER (WHERE fight_stats_available) AS fights_with_stats,
COUNT(*) FILTER (WHERE title_fight) AS title_fights"""
QUALITY = """
CREATE OR REPLACE VIEW vw_data_quality AS
SELECT
 (SELECT COUNT(*) FROM fact_fight) AS fights,
 (SELECT COUNT(*) FROM dim_fighter) AS fighters,
 (SELECT COUNT(DISTINCT fighter_id) FROM fact_fighter_performance) AS participating_fighters,
 (SELECT COUNT(*) FROM dim_fighter d WHERE NOT EXISTS
    (SELECT 1 FROM fact_fighter_performance p WHERE p.fighter_id = d.fighter_id))
    AS fighters_without_participation,
 (SELECT COUNT(*) FROM fact_fight WHERE fight_stats_available) AS fights_with_stats,
 (SELECT COUNT(*) FROM fact_fight WHERE NOT fight_stats_available) AS fights_without_stats,
 (SELECT COUNT(*) FROM fact_fight WHERE duration_unresolved) AS duration_unresolved_fights,
 (SELECT COUNT(*) FROM dim_fighter WHERE all_career_stats_zero)
    AS fighters_all_career_stats_zero;
"""


def create_analytics_views(connection: duckdb.DuckDBPyConnection) -> None:
    """Create views on the caller's connection without managing its transaction."""
    connection.execute(DETAIL)
    metrics = ', '.join(METRICS)
    for name, keys in [
        ('vw_fighter_summary', 'fighter_id, fighter_name'),
        ('vw_fighter_division_summary',
         'fighter_id, weight_class, fighter_name, division, classification_status'),
    ]:
        connection.execute(f'CREATE OR REPLACE VIEW {name} AS SELECT {keys}, {metrics} '
                           f'FROM vw_fighter_performance GROUP BY {keys}')
    for name, keys in [
        ('vw_event_summary', 'event_id, event_name, event_date, event_location'),
        ('vw_weight_class_summary', 'weight_class, division, classification_status'),
    ]:
        connection.execute(f'CREATE OR REPLACE VIEW {name} AS SELECT {keys}, {COUNTS} '
                           f'FROM vw_fight_overview GROUP BY {keys}')
    connection.execute(QUALITY)
