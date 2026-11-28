"""TRANSFORMED orchestration and fighter transformations."""

import hashlib
import json
import os
import sqlite3
import tempfile
from datetime import UTC, datetime
from pathlib import Path

import pandas as pd

from . import transformation_common as common
from .cdc import add_row_hashes
from .config import EXTRACTED_DB, PROCESSED_DIR

MASTER_SCHEMA = {
    "fight_id": "string",
    "event_id": "string",
    "event_name": "string",
    "event_date": "datetime64[ns]",
    "event_location": "string",
    "weight_class": "string",
    "title_fight": "boolean",
    "winner_id": "string",
    "result_status": "string",
    "method": "string",
    "finish_round": "Int64",
    "finish_time": "string",
    "time_format": "string",
    "referee": "string",
    "details": "string",
    "bonuses": "string",
    "r_fighter_id": "string",
    "r_fighter_name": "string",
    "r_fighter_nick_name": "string",
    "r_height": "string",
    "r_weight_lbs": "Float64",
    "r_reach_inches": "Float64",
    "r_stance": "string",
    "r_dob": "datetime64[ns]",
    "r_slpm": "Float64",
    "r_str_acc": "Float64",
    "r_sapm": "Float64",
    "r_str_def": "Float64",
    "r_td_avg": "Float64",
    "r_td_acc": "Float64",
    "r_td_def": "Float64",
    "r_sub_avg": "Float64",
    "b_fighter_id": "string",
    "b_fighter_name": "string",
    "b_fighter_nick_name": "string",
    "b_height": "string",
    "b_weight_lbs": "Float64",
    "b_reach_inches": "Float64",
    "b_stance": "string",
    "b_dob": "datetime64[ns]",
    "b_slpm": "Float64",
    "b_str_acc": "Float64",
    "b_sapm": "Float64",
    "b_str_def": "Float64",
    "b_td_avg": "Float64",
    "b_td_acc": "Float64",
    "b_td_def": "Float64",
    "b_sub_avg": "Float64",
    "r_total_kd": "Int64",
    "b_total_kd": "Int64",
    "r_total_sig_landed": "Int64",
    "r_total_sig_atmp": "Int64",
    "b_total_sig_landed": "Int64",
    "b_total_sig_atmp": "Int64",
    "r_total_total_str_landed": "Int64",
    "r_total_total_str_atmp": "Int64",
    "b_total_total_str_landed": "Int64",
    "b_total_total_str_atmp": "Int64",
    "r_total_td_success": "Int64",
    "r_total_td_atmp": "Int64",
    "b_total_td_success": "Int64",
    "b_total_td_atmp": "Int64",
    "r_total_sub_att": "Int64",
    "b_total_sub_att": "Int64",
    "r_total_rev": "Int64",
    "b_total_rev": "Int64",
    "r_total_sig_str_landed_head": "Int64",
    "r_total_sig_str_atmp_head": "Int64",
    "b_total_sig_str_landed_head": "Int64",
    "b_total_sig_str_atmp_head": "Int64",
    "r_total_sig_str_landed_body": "Int64",
    "r_total_sig_str_atmp_body": "Int64",
    "b_total_sig_str_landed_body": "Int64",
    "b_total_sig_str_atmp_body": "Int64",
    "r_total_sig_str_landed_leg": "Int64",
    "r_total_sig_str_atmp_leg": "Int64",
    "b_total_sig_str_landed_leg": "Int64",
    "b_total_sig_str_atmp_leg": "Int64",
    "r_total_sig_str_landed_distance": "Int64",
    "r_total_sig_str_atmp_distance": "Int64",
    "b_total_sig_str_landed_distance": "Int64",
    "b_total_sig_str_atmp_distance": "Int64",
    "r_total_sig_str_landed_clinch": "Int64",
    "r_total_sig_str_atmp_clinch": "Int64",
    "b_total_sig_str_landed_clinch": "Int64",
    "b_total_sig_str_atmp_clinch": "Int64",
    "r_total_sig_str_landed_ground": "Int64",
    "r_total_sig_str_atmp_ground": "Int64",
    "b_total_sig_str_landed_ground": "Int64",
    "b_total_sig_str_atmp_ground": "Int64",
    "r_total_ctrl_seconds": "Int64",
    "b_total_ctrl_seconds": "Int64",
    "rounds_fought": "Int64",
    "row_hash": "string",
}

FIGHTER_SCHEMA = {
    "fighter_id": "string",
    "fighter_name": "string",
    "fighter_nick_name": "string",
    "height": "string",
    "weight_lbs": "Float64",
    "reach_inches": "Float64",
    "stance": "string",
    "dob": "datetime64[ns]",
    "slpm": "Float64",
    "str_acc": "Float64",
    "sapm": "Float64",
    "str_def": "Float64",
    "td_avg": "Float64",
    "td_acc": "Float64",
    "td_def": "Float64",
    "sub_avg": "Float64",
    "row_hash": "string",
}

CAREER = ["slpm", "str_acc", "sapm", "str_def", "td_avg", "td_acc", "td_def", "sub_avg"]
FIGHTER_OUTPUT = (
    FIGHTER_SCHEMA
    | dict.fromkeys(["height_cm", "weight_kg", "reach_cm"], "Float64")
    | {"all_career_stats_zero": "boolean"}
)
MASTER_OUTPUT = (
    MASTER_SCHEMA
    | dict.fromkeys(
        [
            "r_height_cm",
            "r_weight_kg",
            "r_reach_cm",
            "b_height_cm",
            "b_weight_kg",
            "b_reach_cm",
        ],
        "Float64",
    )
    | dict.fromkeys(["finish_time_seconds", "fight_duration_seconds"], "Int64")
    | dict.fromkeys(
        [
            "duration_unresolved",
            "all_fight_stats_zero",
            "fight_stats_available",
            "r_all_career_stats_zero",
            "b_all_career_stats_zero",
        ],
        "boolean",
    )
)


def transform_fighter(dataframe: pd.DataFrame) -> pd.DataFrame:
    common.validate_input(dataframe, FIGHTER_SCHEMA, "fighter_id")
    result = dataframe[list(FIGHTER_SCHEMA)].copy().reset_index(drop=True)
    for col, dtype in FIGHTER_SCHEMA.items():
        if col in ("fighter_id", "row_hash"):
            result[col] = result[col].astype("string")
        elif dtype == "Float64":
            result[col] = common.numeric(
                result[col],
                positive=col in ("weight_lbs", "reach_inches"),
                percentage=col in ("str_acc", "str_def", "td_acc", "td_def"),
            )
        elif col == "dob":
            result[col] = common.dates(result[col])
        else:
            result[col] = common.normalize_text(result[col])
    result["height_cm"] = common.height_cm(result["height"])
    result["weight_kg"] = result["weight_lbs"] * 0.45359237
    result["reach_cm"] = result["reach_inches"] * 2.54
    result["all_career_stats_zero"] = common.all_zero(result, CAREER)
    return result


def read_extracted(path):
    frames, metadata = {}, {}
    with sqlite3.connect(
        Path(path).resolve().as_uri() + "?mode=ro", uri=True
    ) as connection:
        connection.execute("BEGIN")
        if (
            connection.execute("PRAGMA integrity_check").fetchall() != [("ok",)]
            or connection.execute("PRAGMA foreign_key_check").fetchall()
        ):
            raise ValueError("EXTRACTED integrity failure")
        for name, schema, key in [
            ("master", MASTER_SCHEMA, "fight_id"),
            ("fighter", FIGHTER_SCHEMA, "fighter_id"),
        ]:
            table = f"extracted_{name}"
            frame = pd.read_sql_query(f"SELECT * FROM {table}", connection)
            common.validate_input(frame, schema, key)
            hashed = add_row_hashes(frame.drop(columns="row_hash"), key)
            if hashed.row_hash.tolist() != frame.row_hash.tolist():
                raise ValueError(f"{table}: hash mismatch")
            meta = pd.read_sql_query(
                "SELECT * FROM extraction_metadata WHERE target_table = ? ORDER BY extraction_id DESC LIMIT 1",
                connection,
                params=(table,),
            )
            if (
                len(meta) != 1
                or meta.iloc[0]["status"] != "SUCCESS"
                or meta.iloc[0]["current_count"] != len(frame)
            ):
                raise ValueError(f"{table}: metadata mismatch")
            metadata[name] = json.loads(meta.to_json(orient="records"))[0]
            frames[name] = frame
    validate_references(frames["master"], frames["fighter"])
    return frames, metadata


def validate_references(master, fighter):
    ids = fighter.fighter_id
    red, blue, winner = master.r_fighter_id, master.b_fighter_id, master.winner_id
    win = master.result_status.eq("win")
    present = winner.notna() & winner.astype("string").str.strip().ne("").fillna(False)
    if not (red.isin(ids) & blue.isin(ids) & red.ne(blue)).all():
        raise ValueError("Invalid participant references")
    if (
        not master.result_status.isin(["win", "draw", "no_contest"]).all()
        or not (win.eq(present) & (~win | (winner.eq(red) | winner.eq(blue))))
        .fillna(False)
        .all()
    ):
        raise ValueError("Invalid winner references")


def validate_output(source, output, schema, key):
    if list(output.columns) != list(schema) or len(source) != len(output):
        raise ValueError("Invalid output schema or count")
    if any(str(output[c].dtype) != dtype for c, dtype in schema.items()):
        raise ValueError("Invalid output dtypes")
    if not output.index.equals(pd.RangeIndex(len(output))):
        raise ValueError("Invalid output index")
    if output[key].duplicated().any() or dict(
        zip(source[key], source.row_hash)
    ) != dict(zip(output[key], output.row_hash)):
        raise ValueError("Invalid output keys or hashes")


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def publish(frames, metadata, processed_dir):
    destination = Path(processed_dir)
    destination.mkdir(parents=True, exist_ok=True)
    names = ["master.parquet", "fighter.parquet", "transformation_manifest.json"]
    with tempfile.TemporaryDirectory(dir=destination) as temp:
        stage = Path(temp)
        manifest = {
            "contract_version": "1.0",
            "created_at": datetime.now(UTC).isoformat(),
            "datasets": {},
        }
        for name, frame in frames.items():
            filename = f"{name}.parquet"
            path = stage / filename
            frame.to_parquet(path, engine="pyarrow", compression="snappy", index=False)
            pd.testing.assert_frame_equal(
                frame, pd.read_parquet(path, engine="pyarrow")
            )
            manifest["datasets"][name] = {
                "rows": len(frame),
                "columns": len(frame.columns),
                "sha256": digest(path),
                "extraction_id": metadata[name]["extraction_id"],
                "source_sha256": metadata[name]["source_sha256"],
                "quality": {
                    c: int(frame[c].sum())
                    for c in frame
                    if c.endswith("_zero")
                    or c in ("duration_unresolved", "fight_stats_available")
                },
            }
        (stage / names[-1]).write_text(json.dumps(manifest, indent=2), encoding="utf-8")
        backup = stage / "backup"
        backup.mkdir()
        for name in names:
            if (destination / name).exists():
                (backup / name).write_bytes((destination / name).read_bytes())
        replaced = []
        try:
            for name in names:
                os.replace(stage / name, destination / name)
                replaced.append(name)
        except Exception:
            for name in reversed(replaced):
                if (backup / name).exists():
                    os.replace(backup / name, destination / name)
                else:
                    (destination / name).unlink()
            raise
    return manifest


def run_transformation(
    extracted_db: Path = EXTRACTED_DB, processed_dir: Path = PROCESSED_DIR
) -> dict:
    from .fight_transformation import transform_master

    source, metadata = read_extracted(extracted_db)
    frames = {
        "master": transform_master(source["master"]),
        "fighter": transform_fighter(source["fighter"]),
    }
    for name, schema, key in [
        ("master", MASTER_OUTPUT, "fight_id"),
        ("fighter", FIGHTER_OUTPUT, "fighter_id"),
    ]:
        validate_output(source[name], frames[name], schema, key)
        frames[name] = frames[name].sort_values(key).reset_index(drop=True)
    validate_references(frames["master"], frames["fighter"])
    return publish(frames, metadata, processed_dir)
