"""Disposable persistence tests; no production paths are used."""
import json
from pathlib import Path
from tempfile import TemporaryDirectory

import pytest
from test_serving_draft import inputs  # noqa: F401

from Utilidades import serving_draft as draft
from Utilidades.serving_sources import sha256


@pytest.fixture
def sources(tmp_path, inputs):  # noqa: F811
    master, fighter = inputs
    master['finish_round'] = master['finish_round'] + 1
    root = tmp_path / 'processed'
    root.mkdir()
    manifest = {'contract_version': '1.0', 'datasets': {}}
    for name, frame in [('master', master), ('fighter', fighter)]:
        path = root / f'{name}.parquet'
        frame.to_parquet(path, index=False)
        flags = [c for c in frame if c.endswith('all_career_stats_zero')]
        if name == 'master':
            flags += ['duration_unresolved', 'all_fight_stats_zero', 'fight_stats_available']
        manifest['datasets'][name] = {
            'rows': len(frame), 'columns': len(frame.columns),
            'sha256': sha256(path.read_bytes()), 'source_sha256': 'a' * 64,
            'extraction_id': 1, 'quality': {c: int(frame[c].sum()) for c in flags},
        }
    (root / 'transformation_manifest.json').write_text(json.dumps(manifest), encoding='utf-8')
    return root


@pytest.fixture
def schema():
    return Path(__file__).resolve().parents[1] / 'docs' / 'serving_schema.sql'


def fingerprints(root):
    return {p.name: sha256(p.read_bytes()) for p in root.iterdir() if p.is_file()}


def test_persistence(sources, schema):
    before = fingerprints(sources)
    result = draft.run_draft(sources, schema)
    assert result['counts'] == dict(zip(draft.TABLES, [1, 1, 3, 3, 3, 6, 2], strict=True))
    assert result['comparisons'] == 134
    assert result['manifest_sha256'] == before['transformation_manifest.json']
    assert result['reproducible'] and result['temporary_cleanup']
    assert result['sources_unchanged'] and result['published'] is False
    assert fingerprints(sources) == before


@pytest.mark.parametrize('scenario', ['manifest', 'parquet'])
def test_rejection(sources, schema, scenario):
    if scenario == 'manifest':
        path = sources / 'transformation_manifest.json'
        data = json.loads(path.read_text())
        data['contract_version'] = 'INVALID'
        path.write_text(json.dumps(data))
        expected = 'Invalid manifest contract'
    else:
        path = sources / 'master.parquet'
        with path.open('ab') as file:
            file.write(b'CORRUPTED')
        expected = 'Hash mismatch: master'
    before = fingerprints(sources)
    with pytest.raises(ValueError, match=expected):
        draft.run_draft(sources, schema)
    assert fingerprints(sources) == before


def test_failure_cleanup_and_recovery(sources, schema, tmp_path, monkeypatch):
    paths = []
    before = fingerprints(sources)

    def tracked(*args, **kwargs):
        temp = TemporaryDirectory(*args, dir=tmp_path, **kwargs)
        paths.append(Path(temp.name))
        return temp

    def fail(*args):
        raise RuntimeError('Simulated validation failure')

    with monkeypatch.context() as patch:
        patch.setattr(draft, 'TemporaryDirectory', tracked)
        patch.setattr(draft, 'validate_persisted', fail)
        with pytest.raises(RuntimeError, match='Simulated validation failure'):
            draft.run_draft(sources, schema)
    assert paths and all(not p.exists() for p in paths)
    assert fingerprints(sources) == before
    assert draft.run_draft(sources, schema)['published'] is False


def test_independent_rebuilds(sources, schema, monkeypatch):
    observed = []
    original = draft.validate_persisted

    def capture(con, tables):
        original(con, tables)
        observed.append({
            name: con.execute(f'SELECT * FROM {name} ORDER BY {key}').fetchall()
            for name, key in zip(draft.TABLES, draft.KEYS, strict=True)
            if name != 'serving_metadata'
        })

    monkeypatch.setattr(draft, 'validate_persisted', capture)
    draft.run_draft(sources, schema)
    draft.run_draft(sources, schema)
    assert len(observed) == 4
    assert all(item == observed[0] for item in observed[1:])


def test_nullable_persistence(sources, schema):
    import pandas as pd

    path = sources / 'master.parquet'
    master = pd.read_parquet(path)
    for column in ('r_total_sig_landed', 'finish_time', 'finish_time_seconds',
                   'fight_duration_seconds', 'rounds_fought'):
        master.loc[0, column] = None
    master.loc[0, 'duration_unresolved'] = True
    master.loc[0, 'fight_stats_available'] = False
    master.to_parquet(path, index=False)
    manifest_path = sources / 'transformation_manifest.json'
    manifest = json.loads(manifest_path.read_text())
    entry = manifest['datasets']['master']
    entry['sha256'] = sha256(path.read_bytes())
    entry['quality'] = {c: int(master[c].sum()) for c in entry['quality']}
    manifest_path.write_text(json.dumps(manifest))
    result = draft.run_draft(sources, schema)
    assert result['counts']['fact_fighter_performance'] == 6
    assert result['reproducible'] and result['sources_unchanged']
