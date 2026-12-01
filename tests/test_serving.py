"""Publication and rollback tests using disposable inputs."""
import duckdb
import pytest
from test_serving_draft import inputs  # noqa: F401
from test_serving_persistence import sources  # noqa: F401

from Utilidades import serving


def test_publish(sources, tmp_path):  # noqa: F811
    target = tmp_path / 'serving.db'
    result = serving.build_serving(sources, target)
    assert result['published'] and result['sources_unchanged']
    assert len(result['views']) == 7
    with duckdb.connect(str(target), read_only=True) as con:
        assert con.execute('SELECT COUNT(*) FROM vw_fighter_performance').fetchone()[0] == 6
    assert not list(tmp_path.glob('.serving-*'))


@pytest.mark.parametrize('stage', ['create_analytics_views', 'validate_views', 'verify_sources'])
def test_preserve_previous(sources, tmp_path, monkeypatch, stage):  # noqa: F811
    target = tmp_path / 'serving.db'
    serving.build_serving(sources, target)
    before = target.read_bytes()

    def fail(*args):
        raise RuntimeError('injected failure')

    with monkeypatch.context() as patch:
        patch.setattr(serving, stage, fail)
        with pytest.raises(RuntimeError, match='injected failure'):
            serving.build_serving(sources, target)
    assert target.read_bytes() == before
    assert not list(tmp_path.glob('.serving-*'))
    assert serving.build_serving(sources, target)['published']


def test_reject_source_destination(sources):  # noqa: F811
    with pytest.raises(ValueError, match='outside processed'):
        serving.build_serving(sources, sources / 'master.parquet')


def test_rebuild(sources, tmp_path):  # noqa: F811
    target = tmp_path / 'serving.db'
    first = serving.build_serving(sources, target)
    with duckdb.connect(str(target), read_only=True) as con:
        rows = con.execute('SELECT * FROM vw_fighter_summary ORDER BY fighter_id').fetchall()
    second = serving.build_serving(sources, target)
    with duckdb.connect(str(target), read_only=True) as con:
        assert rows == con.execute('SELECT * FROM vw_fighter_summary ORDER BY fighter_id').fetchall()
    assert first['counts'] == second['counts']
    assert first['views'] == second['views']
