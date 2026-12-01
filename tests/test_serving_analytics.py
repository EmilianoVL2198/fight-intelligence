"""Independent analytical contract tests with explicit synthetic inserts."""
from pathlib import Path

import duckdb
import pytest

from Utilidades.serving_analytics import create_analytics_views


@pytest.fixture
def con():
    with duckdb.connect(':memory:') as db:
        db.execute((Path(__file__).resolve().parents[1] / 'docs/serving_schema.sql').read_text())
        db.execute("INSERT INTO dim_date VALUES ('2020-01-01',2020,1,1,1)")
        db.execute("INSERT INTO dim_event VALUES ('e','Event','2020-01-01',NULL)")
        db.execute("INSERT INTO dim_weight_class VALUES ('Lightweight','Lightweight','exact'),"
                   "('Bout',NULL,'unresolved')")
        db.execute("INSERT INTO dim_fighter (fighter_id,fighter_name,row_hash,"
                   "all_career_stats_zero) VALUES ('a','A','h',FALSE),"
                   "('b','B','h',FALSE),('c','C','h',TRUE)")
        for i, category, method, winner, status, available, duration, landed, attempted in [
            ('1', 'Lightweight', "TKO - Doctor's Stoppage", 'a', 'win', True, 60, 1, 2),
            ('2', 'Lightweight', 'Decision', 'a', 'win', True, 120, 9, 10),
            ('3', 'Bout', None, None, 'no_contest', False, None, None, None),
            ('4', 'Bout', None, None, 'draw', True, 0, 0, 0),
        ]:
            db.execute("INSERT INTO fact_fight (fight_id,event_id,event_date,weight_class,"
                       "winner_id,result_status,method,r_fighter_id,b_fighter_id,rounds_fought,"
                       "row_hash,fight_duration_seconds,duration_unresolved,all_fight_stats_zero,"
                       "fight_stats_available) VALUES (?,'e','2020-01-01',?,?,?,?,'a','b',1,"
                       "'h',?,?,FALSE,?)",
                       [i, category, winner, status, method, duration, duration is None, available])
            for fighter, opponent, corner in [('a', 'b', 'red'), ('b', 'a', 'blue')]:
                outcome = ('win' if fighter == winner else 'loss') if winner else status
                own, received = (landed, 0) if fighter == 'a' else (0, landed)
                own_atmp, received_atmp = (attempted, 0) if fighter == 'a' else (0, attempted)
                db.execute("INSERT INTO fact_fighter_performance (fight_id,fighter_id,opponent_id,"
                           "corner,outcome,row_hash,total_sig_landed,total_sig_atmp,"
                           "opponent_total_sig_landed,opponent_total_sig_atmp,total_td_success,"
                           "total_td_atmp,opponent_total_td_success,opponent_total_td_atmp,"
                           "total_sub_att,total_ctrl_seconds) VALUES (?,?,?,?,?,'h',?,?,?,?,0,0,"
                           "0,0,0,0)",
                           [i, fighter, opponent, corner, outcome, own, own_atmp,
                            received, received_atmp])
        create_analytics_views(db)
        yield db


@pytest.mark.parametrize('view,count', [
    ('vw_fight_overview', 4), ('vw_fighter_performance', 8),
    ('vw_fighter_summary', 2), ('vw_fighter_division_summary', 4),
    ('vw_event_summary', 1), ('vw_weight_class_summary', 2), ('vw_data_quality', 1),
])
def test_grain(con, view, count):
    assert con.execute(f'SELECT COUNT(*) FROM {view}').fetchone() == (count,)


def test_weighted_rates(con):
    row = con.execute("SELECT sig_str_accuracy_pct,slpm,win_pct,finish_win_pct,"
                      "stats_fights,timed_stats_fights FROM vw_fighter_summary "
                      "WHERE fighter_id='a'").fetchone()
    assert row == pytest.approx((100 * 10 / 12, 60 * 10 / 180, 200 / 3, 50, 3, 2))


def test_null_denominators(con):
    assert con.execute("SELECT sig_str_accuracy_pct,slpm,td_accuracy_pct,division "
                       "FROM vw_fighter_division_summary WHERE fighter_id='a' "
                       "AND weight_class='Bout'").fetchone() == (None, None, None, None)


def test_quality(con):
    assert con.execute('SELECT * FROM vw_data_quality').fetchone() == (4, 3, 2, 1, 3, 1, 1, 1)


def test_context(con):
    assert con.execute('SELECT fights,decisive_fights,draws,no_contests,fights_with_stats,'
                       'title_fights FROM vw_event_summary').fetchone() == (4, 2, 1, 1, 3, 0)
    assert con.execute("SELECT winner_name FROM vw_fight_overview WHERE fight_id='3'").fetchone() == (None,)


def test_recreate(con):
    create_analytics_views(con)
    assert con.execute('SELECT COUNT(*) FROM vw_fighter_performance').fetchone() == (8,)
