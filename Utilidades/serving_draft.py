"""Experimental persistence only: never publish to a production path."""
from datetime import UTC, datetime
from pathlib import Path
from tempfile import TemporaryDirectory

import duckdb
import pandas as pd

from .serving_dimensions import build_dimensions
from .serving_facts import build_facts
from .serving_sources import read_sources, sha256
from .serving_validation import validate_model

TABLES = ('dim_date', 'dim_event', 'dim_weight_class', 'dim_fighter', 'fact_fight', 'fact_fighter_performance', 'serving_metadata')
KEYS = ('event_date', 'event_id', 'weight_class', 'fighter_id', 'fight_id', 'fight_id, corner', 'dataset')


def verify_sources(source, manifest, manifest_hash):
    if sha256((source / 'transformation_manifest.json').read_bytes()) != manifest_hash:
        raise ValueError('Manifest changed')
    for name, entry in manifest['datasets'].items():
        if sha256((source / f'{name}.parquet').read_bytes()) != entry['sha256']:
            raise ValueError(f'Source changed: {name}')


def metadata(manifest, manifest_hash):
    now = datetime.now(UTC)
    return pd.DataFrame([
        {'dataset': name, 'contract_version': '1.0', 'built_at': now,
             'manifest_sha256': manifest_hash, 'parquet_sha256': entry['sha256'],
             'source_sha256': entry['source_sha256'], 'extraction_id': entry['extraction_id'],
             'source_rows': entry['rows'], 'source_columns': entry['columns']}
        for name, entry in sorted(manifest['datasets'].items())
    ])


def validate_persisted(con, tables):
    for name in TABLES:
        con.register('expected_frame', tables[name])
        try:
            columns = ', '.join('"' + c + '"' for c in tables[name].columns)
            # DuckDB coerces dates/timestamps to the common SQL type for comparison.
            for left, right in [(name, 'expected_frame'), ('expected_frame', name)]:
                count = con.execute(f'SELECT COUNT(*) FROM (SELECT {columns} FROM {left} EXCEPT ALL SELECT {columns} FROM {right}) AS differences').fetchall()[0][0]
                if count:
                    raise ValueError(f'Persisted mismatch: {name}')
        finally:
            con.unregister('expected_frame')


def run_draft(processed_dir: Path, schema_path: Path) -> dict:
    """Build twice in disposable directories; return counts, never a database path."""
    source = processed_dir.resolve()
    master, fighter, manifest, digest = read_sources(source)
    tables = {**build_dimensions(master, fighter), **build_facts(master)}
    checks = validate_model(master, fighter, tables)
    tables['serving_metadata'] = metadata(manifest, digest)
    ddl = schema_path.read_text(encoding='utf-8')
    fingerprints = []
    try:
        with TemporaryDirectory(prefix='fight-serving-') as folder:
            for attempt in range(2):
                path = Path(folder) / f'draft-{attempt}.db'
                with duckdb.connect(str(path)) as con:
                    con.execute(ddl).fetchall()
                    for name in TABLES:
                        con.register('incoming', tables[name])
                        con.execute(f'INSERT INTO {name} BY NAME SELECT * FROM incoming').fetchall()
                        con.unregister('incoming')
                    con.execute('CHECKPOINT').fetchall()
                if Path(str(path) + '.wal').exists():
                    raise ValueError('Unexpected WAL after close')
                with duckdb.connect(str(path), read_only=True) as con:
                    validate_persisted(con, tables)
                    fingerprints.append({name: sha256(repr(con.execute(f'SELECT * FROM {name} ORDER BY {key}').fetchall()).encode()) for name, key in zip(TABLES, KEYS, strict=True) if name != 'serving_metadata'})
            if fingerprints[0] != fingerprints[1]:
                raise ValueError('Logical rebuild mismatch')
        if Path(folder).exists():
            raise ValueError('Temporary directory not removed')
    finally:
        verify_sources(source, manifest, digest)
    return {'counts': {name: len(tables[name]) for name in TABLES}, 'comparisons': checks,
            'manifest_sha256': digest, 'reproducible': True, 'temporary_cleanup': True,
            'sources_unchanged': True, 'published': False}
