"""Pruebas del contrato MASTER sin acceso a archivos ni SQLite."""

import pandas as pd
import pytest

from Utilidades.fight_transformation import _MASTER_SCHEMA, transform_master


@pytest.fixture
def snapshot() -> pd.DataFrame:
    """Construye una fila TEXT válida con estadísticas completas."""
    row = {c: "" for c in _MASTER_SCHEMA}
    for c, dtype in _MASTER_SCHEMA.items():
        if dtype in {"Int64", "Float64"}:
            row[c] = "0"
        if c.endswith(("_weight_lbs", "_reach_inches")):
            row[c] = "100"
    row.update(
        fight_id="001",
        event_id="002",
        r_fighter_id="003",
        b_fighter_id="004",
        row_hash="a" * 64,
        title_fight="0",
        finish_round="2",
        finish_time="1:11",
        time_format="3 Rnd (5-5-5)",
        rounds_fought="2",
        r_height="5' 9\"",
        event_date="2024-02-29",
    )
    return pd.DataFrame([row])


@pytest.mark.parametrize(
    "fmt",
    [
        "3 Rnd (5-5-5)",
        "5 Rnd (5-5-5-5-5)",
        "2 Rnd (10-5)",
        "3 Rnd (10-5-5)",
        "3 Rnd + OT (5-5-5-5)",
        "1 Rnd + OT (12-3)",
        "2 Rnd (10-10)",
        "3 Rnd (3-3-3)",
        "No Time Limit",
        "2 Rnd (5-5)",
        "1 Rnd (20)",
        "1 Rnd (15)",
        "3 Rnd (10-10-10)",
        "1 Rnd + 2OT (15-3-3)",
        "3 Rnd (4-4-4)",
        "1 Rnd (10)",
        "1 Rnd (12)",
        "3 Rnd (10-10-5)",
        "2 Rnd (3-3)",
        "1 Rnd + OT (30-5)",
        "1 Rnd (18)",
        "1 Rnd (30)",
        "1 Rnd + OT (15-10)",
        "1 Rnd + OT (15-3)",
        "Unlimited Rnd  (15)",
        "5 Rnd (3-3-3-3-3)",
        "4 Rnd (10-10-10-10)",
        "3 Rnd (2-2-2)",
        "5 Rnd (4-4-4-4-4)",
        "1 Rnd + OT (31-5)",
        "Unlimited Rnd (10)",
        "Unlimited Rnd (20)",
        "3 Rnd (8-8-8)",
        "1 Rnd + OT (27-3)",
        "1 Rnd + OT (30-3)",
        "1 Rnd + 2OT (24-3-3)",
    ],
)
def test_historical_formats(snapshot: pd.DataFrame, fmt: str) -> None:
    """Los 36 formatos observados permiten resolver el primer asalto."""
    snapshot.loc[0, ["time_format", "finish_round"]] = [fmt, "1"]
    result = transform_master(snapshot)
    assert result.loc[0, "fight_duration_seconds"] == 71
    assert not result.loc[0, "duration_unresolved"]


@pytest.mark.parametrize(
    ("fmt", "round_number", "time", "expected"),
    [
        ("3 Rnd (5-5-5)", "2", "1:11", 371),
        ("2 Rnd (10-5)", "2", "1:11", 671),
        ("1 Rnd + OT (12-3)", "2", "1:11", 791),
        ("1 Rnd + 2OT (15-3-3)", "3", "3:00", 1260),
        ("Unlimited Rnd  (15)", "6", "0:01", 4501),
        ("No Time Limit", "1", "90:00", 5400),
        ("No Time Limit", "2", "1:00", None),
        ("3 Rnd (5-5-5)", "4", "1:00", None),
        ("3 Rnd (5-5-5)", "0", "1:00", None),
        ("3 Rnd (5-5-5)", "1", "5:01", None),
        ("3 Rnd (5-5-5)", "1", "5:99", None),
        ("3 Rnd (5-5-5)", "1", "0:00", 0),
        ("unknown", "1", "1:00", None),
        ("3 Rnd (5-5-5)", "", "1:00", None),
        ("3 Rnd (5-5-5)", "1", "", None),
        ("", "1", "1:00", None),
        ("2 Rnd (5)", "1", "1:00", None),
        ("Unlimited Rnd (0)", "1", "0:00", None),
    ],
)
def test_duration(
    snapshot: pd.DataFrame, fmt: str, round_number: str, time: str, expected: int | None
) -> None:
    """Verifica límites, tiempos extra y excepciones de duración."""
    snapshot.loc[0, ["time_format", "finish_round", "finish_time"]] = [
        fmt,
        round_number,
        time,
    ]
    snapshot.loc[0, "rounds_fought"] = "0"
    result = transform_master(snapshot).iloc[0]
    assert bool(result.duration_unresolved) == (expected is None)
    if expected is None:
        assert pd.isna(result.fight_duration_seconds)
    else:
        assert result.fight_duration_seconds == expected
    if time in {"5:99", ""}:
        assert pd.isna(result.finish_time_seconds)


@pytest.mark.parametrize(
    ("column", "value"),
    [
        ("fight_id", ""),
        ("fight_id", "  "),
        ("row_hash", "A" * 64),
        ("row_hash", "a" * 63),
        ("row_hash", None),
        ("title_fight", "2"),
        ("title_fight", "True"),
        ("event_date", "2024-2-01"),
        ("event_date", "2023-02-29"),
        ("event_date", "9999-01-01"),
        ("finish_round", "abc"),
        ("finish_round", "-1"),
        ("finish_round", "1.5"),
        ("r_total_kd", "-1"),
        ("r_total_kd", "1.2"),
        ("r_total_kd", "9223372036854775808"),
        ("r_slpm", "NaN"),
        ("r_slpm", "inf"),
        ("r_slpm", "-0.1"),
        ("r_str_acc", "101"),
        ("b_td_def", "-1"),
        ("r_weight_lbs", "0"),
        ("b_reach_inches", "-1"),
        ("r_height", "5' 12\""),
        ("r_height", "invalid"),
        ("r_height", "0' 0\""),
        ("r_total_kd", 1),
    ],
)
def test_invalid_values(snapshot: pd.DataFrame, column: str, value: object) -> None:
    """Rechaza valores inválidos con identificación de columna."""
    snapshot[column] = snapshot[column].astype(object)
    snapshot.loc[0, column] = value
    with pytest.raises(ValueError, match=column):
        transform_master(snapshot)


@pytest.mark.parametrize(
    "kind", ["missing", "extra", "duplicate_column", "duplicate_key"]
)
def test_invalid_schema(snapshot: pd.DataFrame, kind: str) -> None:
    """Rechaza esquemas y llaves inválidos."""
    if kind == "missing":
        snapshot = snapshot.drop(columns="row_hash")
    elif kind == "extra":
        snapshot = snapshot.assign(extra="x")
    elif kind == "duplicate_column":
        snapshot = pd.concat([snapshot, snapshot[["fight_id"]]], axis=1)
    else:
        snapshot = pd.concat([snapshot, snapshot], ignore_index=True)
    with pytest.raises(ValueError):
        transform_master(snapshot)


def test_schema_and_purity(snapshot: pd.DataFrame) -> None:
    """Comprueba orden, tipos, índice, determinismo y no mutación."""
    snapshot.index = [42]
    original = snapshot.copy(deep=True)
    result = transform_master(snapshot)
    pd.testing.assert_frame_equal(snapshot, original)
    pd.testing.assert_frame_equal(
        result, transform_master(snapshot[snapshot.columns[::-1]])
    )
    assert result.shape == (1, 107)
    assert isinstance(result.index, pd.RangeIndex)
    assert list(result.columns[:94]) == list(_MASTER_SCHEMA)
    for column, dtype in _MASTER_SCHEMA.items():
        assert str(result[column].dtype) == dtype
    assert result.fight_id.iloc[0] == "001"
    assert result.row_hash.iloc[0] == "a" * 64
    assert pd.isna(result.winner_id.iloc[0])
    assert result.r_height_cm.iloc[0] == pytest.approx(175.26)
    assert result.r_weight_kg.iloc[0] == pytest.approx(45.359237)
    assert result.r_reach_cm.iloc[0] == pytest.approx(254)
    assert list(result.columns[94:]) == [
        "r_height_cm",
        "r_weight_kg",
        "r_reach_cm",
        "b_height_cm",
        "b_weight_kg",
        "b_reach_cm",
        "finish_time_seconds",
        "fight_duration_seconds",
        "duration_unresolved",
        "all_fight_stats_zero",
        "fight_stats_available",
        "r_all_career_stats_zero",
        "b_all_career_stats_zero",
    ]
    assert (
        list(map(str, result.dtypes.iloc[94:]))
        == ["Float64"] * 6 + ["Int64"] * 2 + ["boolean"] * 5
    )


def test_empty(snapshot: pd.DataFrame) -> None:
    """Un snapshot vacío conserva el esquema completo."""
    result = transform_master(snapshot.iloc[:0])
    assert result.shape == (0, 107)
    assert result.dtypes.equals(transform_master(snapshot).dtypes)


@pytest.mark.parametrize(
    ("stat", "rounds", "zero", "available"),
    [
        ("0", "2", True, False),
        ("1", "2", False, True),
        ("", "2", False, False),
        ("1", "0", False, False),
        ("1", "", False, False),
    ],
)
def test_quality(
    snapshot: pd.DataFrame, stat: str, rounds: str, zero: bool, available: bool
) -> None:
    """Distingue ceros, faltantes y disponibilidad conservadora."""
    snapshot.loc[0, ["r_total_kd", "rounds_fought"]] = [stat, rounds]
    result = transform_master(snapshot).iloc[0]
    assert bool(result.all_fight_stats_zero) == zero
    assert bool(result.fight_stats_available) == available


def test_text_and_career(snapshot: pd.DataFrame) -> None:
    """Preserva identificadores y literales; normaliza texto y nulos."""
    snapshot.loc[0, ["winner_id", "details", "referee", "r_slpm", "b_slpm"]] = [
        " 003 ",
        "a\r\nb\rc",
        "NA",
        "",
        "0",
    ]
    result = transform_master(snapshot).iloc[0]
    assert result.winner_id == " 003 "
    assert result.details == "a\nb\nc"
    assert result.referee == "NA"
    assert not result.r_all_career_stats_zero
    assert result.b_all_career_stats_zero
    assert pd.isna(result.r_slpm)


@pytest.mark.parametrize("status", ["draw", "no_contest"])
def test_no_winner(snapshot: pd.DataFrame, status: str) -> None:
    """Conserva combates sin ganador oficial."""
    snapshot.loc[0, "result_status"] = status
    result = transform_master(snapshot)
    assert len(result) == 1
    assert result.result_status.iloc[0] == status
    assert pd.isna(result.winner_id.iloc[0])
