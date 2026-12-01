"""Independent reconciliation of source and dimensional data."""
import pandas as pd

from .serving_facts import FIGHT_COLUMNS, SNAPSHOTS


def validate_model(master, fighter, tables):
    """Reject discrepancies in facts and catalog before persistence."""
    original = master.set_index('fight_id').sort_index()
    facts = tables['fact_fight'].set_index('fight_id').sort_index()
    pd.testing.assert_frame_equal(facts, original[[c for c in FIGHT_COLUMNS if c != 'fight_id']])
    pd.testing.assert_frame_equal(
        tables['dim_fighter'].set_index('fighter_id').sort_index(),
        fighter.set_index('fighter_id').sort_index(),
    )
    performance = tables['fact_fighter_performance']
    if len(performance) != 2 * len(master):
        raise ValueError('Invalid participation count')
    stats = [c[2:] for c in master if c.startswith('r_total_')]
    checks = 0
    for own, rival, corner in [('r_', 'b_', 'red'), ('b_', 'r_', 'blue')]:
        rows = performance.loc[performance.corner.eq(corner)].set_index('fight_id').sort_index()
        mapping = {'fighter_id': own + 'fighter_id', 'opponent_id': rival + 'fighter_id', 'row_hash': 'row_hash'}
        mapping.update({'snapshot_' + c: own + c for c in SNAPSHOTS})
        mapping.update({c: own + c for c in stats})
        mapping.update({'opponent_' + c: rival + c for c in stats})
        for target, source in mapping.items():
            pd.testing.assert_series_equal(rows[target], original[source], check_names=False)
            checks += 1
        outcome = original.result_status.mask(original.result_status.eq('win'), 'loss').mask(
            original.winner_id.eq(original[own + 'fighter_id']).fillna(False), 'win')
        pd.testing.assert_series_equal(rows.outcome, outcome, check_names=False)
        checks += 1
    return checks
