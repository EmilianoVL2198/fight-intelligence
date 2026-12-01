"""Read-only validation of TRANSFORMED inputs."""
import hashlib
import json
import re
from pathlib import Path

import pandas as pd

from .transformation import FIGHTER_OUTPUT, MASTER_OUTPUT, validate_references


def sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def validate_frames(master: pd.DataFrame, fighter: pd.DataFrame) -> None:
    for frame, schema, key in ((master, MASTER_OUTPUT, 'fight_id'),
                               (fighter, FIGHTER_OUTPUT, 'fighter_id')):
        if frame.empty or list(frame.columns) != list(schema):
            raise ValueError(f'Invalid schema or empty input: {key}')
        if any(str(frame[c].dtype) != t for c, t in schema.items()):
            raise ValueError(f'Invalid dtypes: {key}')
        if frame[key].isna().any() or frame[key].str.strip().eq('').any() or frame[key].duplicated().any():
            raise ValueError(f'Invalid key: {key}')
        if not frame.row_hash.str.fullmatch(r'[0-9a-f]{64}').fillna(False).all():
            raise ValueError('Invalid row_hash')
    validate_references(master, fighter)
    required = ['event_id', 'event_date', 'weight_class', 'result_status',
                'duration_unresolved', 'all_fight_stats_zero', 'fight_stats_available',
                'r_all_career_stats_zero', 'b_all_career_stats_zero']
    if master[required].isna().any().any() or fighter['all_career_stats_zero'].isna().any():
        raise ValueError('Missing required values')
    for col in ['event_id', 'weight_class']:
        if master[col].str.strip().eq('').any():
            raise ValueError(f'Blank {col}')
    if master[['rounds_fought', 'finish_round', 'finish_time_seconds']].lt(0).any().any():
        raise ValueError('Invalid timing values')
    events = master[['event_id', 'event_name', 'event_date', 'event_location']].drop_duplicates()
    if events.event_id.duplicated().any():
        raise ValueError('Conflicting event attributes')
    stats = [c for c in master if c.startswith(('r_total_', 'b_total_'))]
    if master[stats].lt(0).any().any():
        raise ValueError('Invalid fight statistics')
    for c in stats:
        if '_landed' in c:
            attempted = c.replace('_landed', '_atmp')
            if master[c].gt(master[attempted]).any():
                raise ValueError(f'Landed exceeds attempted: {c}')
        elif c.endswith('_td_success') and master[c].gt(master[c.replace('_success', '_atmp')]).any():
            raise ValueError('Invalid takedowns')
    complete = master[stats].notna().all(axis=1)
    zero = complete & master[stats].eq(0).fillna(False).all(axis=1)
    available = master.rounds_fought.gt(0).fillna(False) & complete & ~zero
    if not master.all_fight_stats_zero.eq(zero).all() or not master.fight_stats_available.eq(available).all():
        raise ValueError('Invalid fight statistics flags')
    if not master.duration_unresolved.eq(master.fight_duration_seconds.isna()).all() or master.fight_duration_seconds.dropna().lt(0).any():
        raise ValueError('Invalid duration')
    career = ['slpm', 'str_acc', 'sapm', 'str_def', 'td_avg', 'td_acc', 'td_def', 'sub_avg']
    for frame, prefix in ((fighter, ''), (master, 'r_'), (master, 'b_')):
        zero = frame[[prefix + c for c in career]].eq(0).fillna(False).all(axis=1)
        if not frame[prefix + 'all_career_stats_zero'].eq(zero).fillna(False).all():
            raise ValueError('Invalid career statistics flag')


def read_sources(processed_dir: Path) -> tuple[pd.DataFrame, pd.DataFrame, dict, str]:
    """Read and reconcile manifest and Parquet without writing to disk."""
    path = processed_dir / 'transformation_manifest.json'
    raw = path.read_bytes()
    manifest = json.loads(raw)
    if manifest.get('contract_version') != '1.0' or set(manifest['datasets']) != {'master', 'fighter'}:
        raise ValueError('Invalid manifest contract')
    frames = {}
    for name in ('master', 'fighter'):
        entry = manifest['datasets'][name]
        parquet = processed_dir / f'{name}.parquet'
        data = parquet.read_bytes()
        if sha256(data) != entry['sha256']:
            raise ValueError(f'Hash mismatch: {name}')
        if not re.fullmatch(r'[0-9a-f]{64}', entry['source_sha256']) or type(entry['extraction_id']) is not int or entry['extraction_id'] < 1:
            raise ValueError('Invalid provenance')
        from io import BytesIO
        frame = pd.read_parquet(BytesIO(data))
        if frame.shape != (entry['rows'], entry['columns']):
            raise ValueError(f'Shape mismatch: {name}')
        flags = ['all_career_stats_zero'] if name == 'fighter' else ['duration_unresolved', 'all_fight_stats_zero', 'fight_stats_available', 'r_all_career_stats_zero', 'b_all_career_stats_zero']
        if {c: int(frame[c].sum()) for c in flags} != entry['quality']:
            raise ValueError(f'Quality mismatch: {name}')
        frames[name] = frame
    validate_frames(frames['master'], frames['fighter'])
    if path.read_bytes() != raw or any(sha256((processed_dir / f'{n}.parquet').read_bytes()) != manifest['datasets'][n]['sha256'] for n in frames):
        raise ValueError('Inputs changed during read')
    return frames['master'], frames['fighter'], manifest, sha256(raw)
