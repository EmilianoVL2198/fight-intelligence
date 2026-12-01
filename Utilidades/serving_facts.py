"""Pure fact builders; one fight and two reciprocal participations."""
import pandas as pd

FIGHT_COLUMNS = ['fight_id', 'event_id', 'event_date', 'weight_class', 'title_fight',
                 'winner_id', 'result_status', 'method', 'finish_round', 'finish_time',
                 'time_format', 'referee', 'details', 'bonuses', 'r_fighter_id',
                 'b_fighter_id', 'rounds_fought', 'row_hash', 'finish_time_seconds',
                 'fight_duration_seconds', 'duration_unresolved', 'all_fight_stats_zero',
                 'fight_stats_available']
SNAPSHOTS = ['fighter_name', 'fighter_nick_name', 'height', 'weight_lbs', 'reach_inches',
             'stance', 'dob', 'slpm', 'str_acc', 'sapm', 'str_def', 'td_avg', 'td_acc',
             'td_def', 'sub_avg', 'height_cm', 'weight_kg', 'reach_cm', 'all_career_stats_zero']


def build_facts(master: pd.DataFrame) -> dict[str, pd.DataFrame]:
    fights = master[FIGHT_COLUMNS].copy().sort_values('fight_id').reset_index(drop=True)
    totals = [c[2:] for c in master if c.startswith('r_total_')]
    corners = []
    for own, rival, corner in [('r_', 'b_', 'red'), ('b_', 'r_', 'blue')]:
        data = {'fight_id': master.fight_id, 'fighter_id': master[own + 'fighter_id'],
                'opponent_id': master[rival + 'fighter_id'], 'corner': corner,
                'outcome': master.result_status.mask(master.result_status.eq('win'), 'loss').mask(master.winner_id.eq(master[own + 'fighter_id']).fillna(False), 'win'),
                'row_hash': master.row_hash}
        data.update({'snapshot_' + c: master[own + c] for c in SNAPSHOTS})
        for c in totals:
            data[c] = master[own + c]
            data['opponent_' + c] = master[rival + c]
        corners.append(pd.DataFrame(data))
    performance = pd.concat(corners, ignore_index=True).sort_values(['fight_id', 'corner']).reset_index(drop=True)
    return {'fact_fight': fights, 'fact_fighter_performance': performance}
