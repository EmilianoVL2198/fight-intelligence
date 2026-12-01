"""Independent synthetic checks for the experimental model."""
import pandas as pd
import pytest

from Utilidades.serving_dimensions import build_dimensions, classify_weight
from Utilidades.serving_facts import build_facts
from Utilidades.serving_sources import validate_frames
from Utilidades.transformation import FIGHTER_OUTPUT, MASTER_OUTPUT


def frame(schema, n):
    defaults = {'string': 'x', 'Int64': 0, 'Float64': 0.0, 'boolean': False,
                'datetime64[ns]': pd.Timestamp('2020-01-01')}
    return pd.DataFrame({c: pd.Series([defaults[t]] * n, dtype=t) for c, t in schema.items()})


@pytest.fixture
def inputs():
    m, f = frame(MASTER_OUTPUT, 3), frame(FIGHTER_OUTPUT, 3)
    f['fighter_id'] = pd.Series(['a', 'b', 'c'], dtype='string')
    m['fight_id'] = pd.Series(['1', '2', '3'], dtype='string')
    m['r_fighter_id'] = pd.Series(['a'] * 3, dtype='string')
    m['b_fighter_id'] = pd.Series(['b'] * 3, dtype='string')
    m['winner_id'] = pd.Series(['a', None, None], dtype='string')
    m['result_status'] = pd.Series(['win', 'draw', 'no_contest'], dtype='string')
    m['weight_class'] = pd.Series(['Lightweight', 'WEC Lightweight', 'Bout'], dtype='string')
    for x in (m, f):
        x['row_hash'] = pd.Series(['a' * 64] * 3, dtype='string')
        for c in x:
            if c.endswith('all_career_stats_zero'):
                x[c] = pd.Series([True] * 3, dtype='boolean')
    m['r_total_sig_landed'] = pd.Series([3, 0, 0], dtype='Int64')
    m['r_total_sig_atmp'] = pd.Series([5, 0, 0], dtype='Int64')
    m['all_fight_stats_zero'] = pd.Series([False, True, True], dtype='boolean')
    m['rounds_fought'] = pd.Series([1, 0, 0], dtype='Int64')
    m['fight_stats_available'] = ~m.all_fight_stats_zero
    return m, f


@pytest.mark.parametrize('label,expected', [('Lightweight', ('Lightweight', 'exact')), ('WEC Lightweight', ('Lightweight', 'mapped')), ('Ultimate Fighter 7 Middleweight Tournament', ('Middleweight', 'mapped')), ('Pride Lightweight', (None, 'unresolved')), ('Bout', (None, 'unresolved'))])
def test_classification(label, expected):
    assert classify_weight(label) == expected


def test_model(inputs):
    m, f = inputs
    validate_frames(m, f)
    d = build_dimensions(m, f)
    facts = build_facts(m)
    assert [len(x) for x in d.values()] == [1, 1, 3, 3]
    p = facts['fact_fighter_performance']
    assert len(p) == 6
    assert p.outcome.value_counts().to_dict() == {'draw': 2, 'no_contest': 2, 'win': 1, 'loss': 1}
    assert p.total_sig_landed.sum() == p.opponent_total_sig_landed.sum() == 3
    assert p.loc[(p.fight_id == '1') & (p.corner == 'blue'), 'opponent_total_sig_landed'].item() == 3


@pytest.mark.parametrize('column,value', [('fight_id', '2'), ('r_fighter_id', 'missing'), ('event_name', 'conflict'), ('winner_id', 'c'), ('r_total_sig_landed', 99), ('fight_stats_available', False)])
def test_invalid(inputs, column, value):
    m, f = inputs
    m.loc[0, column] = value
    with pytest.raises(ValueError):
        validate_frames(m, f)


@pytest.mark.parametrize('column,value', [('rounds_fought', 0), ('rounds_fought', None), ('r_total_sig_landed', None)])
def test_unavailable_valid(inputs, column, value):
    m, f = inputs
    m.loc[0, column] = value
    m.loc[0, 'fight_stats_available'] = False
    validate_frames(m, f)
    m.loc[0, 'fight_stats_available'] = True
    with pytest.raises(ValueError, match='flags'):
        validate_frames(m, f)


def test_partial_zero_is_not_all_zero(inputs):
    m, f = inputs
    m.loc[1, 'r_total_kd'] = None
    m.loc[1, 'all_fight_stats_zero'] = False
    validate_frames(m, f)
    m.loc[1, 'all_fight_stats_zero'] = True
    with pytest.raises(ValueError, match='flags'):
        validate_frames(m, f)


def test_negative_statistics(inputs):
    m, f = inputs
    m.loc[0, 'r_total_kd'] = -1
    with pytest.raises(ValueError, match='statistics'):
        validate_frames(m, f)
