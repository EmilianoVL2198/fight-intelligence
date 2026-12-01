"""Build and publish the validated SERVING database."""
import os
from pathlib import Path
from tempfile import TemporaryDirectory
from time import perf_counter

import duckdb

from .config import PROCESSED_DIR, PROJECT_ROOT, SERVING_DB
from .serving_analytics import create_analytics_views
from .serving_dimensions import build_dimensions
from .serving_draft import TABLES, metadata, validate_persisted, verify_sources
from .serving_facts import build_facts
from .serving_sources import read_sources, sha256
from .serving_validation import validate_model


def validate_views(con: duckdb.DuckDBPyConnection) -> dict:
    """Check view grains, counts and reconciliation against persisted facts."""
    specs = {
        'vw_fight_overview': ('fight_id', 'fact_fight'),
        'vw_fighter_performance': ('fight_id, fighter_id', 'fact_fighter_performance'),
        'vw_fighter_summary': ('fighter_id', 'fact_fighter_performance'),
        'vw_fighter_division_summary': (
            'fighter_id, weight_class',
            'fact_fighter_performance JOIN fact_fight USING (fight_id)',
        ),
        'vw_event_summary': ('event_id', 'fact_fight'),
        'vw_weight_class_summary': ('weight_class', 'fact_fight'),
    }
    counts = {}
    for view, (keys, source) in specs.items():
        # Compare the complete key sets in both directions, including multiplicity.
        expected = f'SELECT DISTINCT {keys} FROM {source}'
        actual = f'SELECT {keys} FROM {view}'
        for left, right in ((actual, expected), (expected, actual)):
            if con.execute(f'SELECT COUNT(*) FROM ({left} EXCEPT ALL {right}) t').fetchone()[0]:
                raise ValueError(f'View grain mismatch: {view}')
        counts[view] = con.execute(f'SELECT COUNT(*) FROM {view}').fetchone()[0]
    for view in ('vw_fighter_summary', 'vw_fighter_division_summary'):
        actual = con.execute(
            f'SELECT SUM(fights), SUM(wins), SUM(losses), SUM(draws), SUM(no_contests) FROM {view}'
        ).fetchone()
        expected = con.execute("""SELECT COUNT(*), COUNT(*) FILTER (WHERE outcome='win'),
            COUNT(*) FILTER (WHERE outcome='loss'), COUNT(*) FILTER (WHERE outcome='draw'),
            COUNT(*) FILTER (WHERE outcome='no_contest') FROM fact_fighter_performance""").fetchone()
        if actual != expected:
            raise ValueError(f'Outcome reconciliation failed: {view}')
    for view in ('vw_event_summary', 'vw_weight_class_summary'):
        actual = con.execute(f'SELECT SUM(fights) FROM {view}').fetchone()[0]
        if actual != counts['vw_fight_overview']:
            raise ValueError(f'Fight reconciliation failed: {view}')
    quality = con.execute('SELECT * FROM vw_data_quality').fetchall()
    expected_quality = con.execute("""SELECT
        (SELECT COUNT(*) FROM fact_fight),
        (SELECT COUNT(*) FROM dim_fighter),
        (SELECT COUNT(DISTINCT fighter_id) FROM fact_fighter_performance),
        (SELECT COUNT(*) FROM dim_fighter WHERE fighter_id NOT IN
            (SELECT fighter_id FROM fact_fighter_performance)),
        (SELECT COUNT(*) FROM fact_fight WHERE fight_stats_available),
        (SELECT COUNT(*) FROM fact_fight WHERE NOT fight_stats_available),
        (SELECT COUNT(*) FROM fact_fight WHERE duration_unresolved),
        (SELECT COUNT(*) FROM dim_fighter WHERE all_career_stats_zero)""").fetchall()
    if quality != expected_quality:
        raise ValueError('Quality reconciliation failed')
    counts['vw_data_quality'] = 1
    return counts


def build_serving(processed_dir: Path = PROCESSED_DIR, serving_db: Path = SERVING_DB) -> dict:
    """Rebuild from verified inputs; replace destination only after validation."""
    started = perf_counter()
    source = processed_dir.resolve()
    destination = serving_db.resolve()
    if destination == source or source in destination.parents:
        raise ValueError('Destination must be outside processed inputs')
    if destination.suffix != '.db':
        raise ValueError('Destination must have .db extension')
    if Path(str(destination) + '.wal').exists():
        raise ValueError('Destination WAL exists; close writers before rebuilding')
    master, fighter, manifest, digest = read_sources(source)
    tables = {**build_dimensions(master, fighter), **build_facts(master)}
    comparisons = validate_model(master, fighter, tables)
    tables['serving_metadata'] = metadata(manifest, digest)
    ddl = (PROJECT_ROOT / 'docs' / 'serving_schema.sql').read_text(encoding='utf-8')
    destination.parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(prefix='.serving-', dir=destination.parent) as folder:
        candidate = Path(folder) / 'candidate.db'
        with duckdb.connect(str(candidate)) as con:
            con.execute(ddl).fetchall()
            for name in TABLES:
                con.register('incoming', tables[name])
                con.execute(f'INSERT INTO {name} BY NAME SELECT * FROM incoming').fetchall()
                con.unregister('incoming')
            create_analytics_views(con)
            con.execute('CHECKPOINT').fetchall()
        with duckdb.connect(str(candidate), read_only=True) as con:
            validate_persisted(con, tables)
            views = validate_views(con)
            anomalies = {
                view: con.execute(f'SELECT COUNT(*) FROM {view} WHERE control_pct > 100').fetchone()[0]
                for view in ('vw_fighter_summary', 'vw_fighter_division_summary')
            }
        if Path(str(candidate) + '.wal').exists() or Path(str(destination) + '.wal').exists():
            raise ValueError('Unexpected WAL before publication')
        verify_sources(source, manifest, digest)
        result = {
            'path': str(destination), 'contract_version': '1.1',
            'counts': {name: len(tables[name]) for name in TABLES},
            'views': views, 'comparisons': comparisons,
            'manifest_sha256': digest,
            'parquet_sha256': {name: entry['sha256'] for name, entry in manifest['datasets'].items()},
            'database_sha256': sha256(candidate.read_bytes()),
            'control_pct_over_100': anomalies,
            'sources_unchanged': True, 'published': True,
            'elapsed_seconds': perf_counter() - started,
        }
        if any(anomalies.values()):
            raise ValueError(f'Control percentage anomalies require review: {anomalies}')
        os.replace(candidate, destination)
    return result
