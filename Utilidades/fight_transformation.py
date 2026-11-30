"""Transformación pura de snapshots MASTER según TRANSFORMED v1.0."""

import math
import re
from collections.abc import Callable
from datetime import date
from decimal import Decimal, InvalidOperation

import pandas as pd

_MASTER_SCHEMA = {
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
_IDS = {"fight_id", "event_id", "winner_id", "r_fighter_id", "b_fighter_id"}
_CAREER = (
    "slpm",
    "str_acc",
    "sapm",
    "str_def",
    "td_avg",
    "td_acc",
    "td_def",
    "sub_avg",
)
_STATS = [c for c in _MASTER_SCHEMA if c.startswith(("r_total_", "b_total_"))]
_MAX_INT = 2**63 - 1


def _missing(value: object) -> bool:
    """Reconoce ausencia sin interpretar marcadores literales."""
    return bool(pd.isna(value)) or isinstance(value, str) and not value.strip()


def _validate(dataframe: pd.DataFrame) -> None:
    """Valida estructura, valores TEXT, llave natural y formato de hashes."""
    if not isinstance(dataframe, pd.DataFrame):
        raise ValueError("MASTER debe ser un DataFrame")  # noqa: TRY004
    if not dataframe.columns.is_unique:
        raise ValueError("MASTER contiene columnas duplicadas")
    missing = set(_MASTER_SCHEMA) - set(dataframe.columns)
    extra = set(dataframe.columns) - set(_MASTER_SCHEMA)
    if missing or extra:
        raise ValueError(f"Esquema MASTER: faltantes={missing}, adicionales={extra}")
    for column in _MASTER_SCHEMA:
        for value in dataframe[column]:
            if not isinstance(value, str) and not pd.api.types.is_scalar(value):
                raise ValueError(f"{column}: valor no escalar {value!r}")
            if not isinstance(value, str) and not _missing(value):
                raise ValueError(f"{column}: se esperaba TEXT, ejemplo {value!r}")
    keys = dataframe["fight_id"]
    if any(_missing(v) for v in keys) or keys.duplicated().any():
        raise ValueError("fight_id: llave vacía o duplicada")
    for value in dataframe["row_hash"]:
        if not isinstance(value, str) or not re.fullmatch(r"[0-9a-f]{64}", value):
            raise ValueError(f"row_hash inválido: {value!r}")


def _text(value: str) -> str:
    """Normaliza exclusivamente saltos de línea."""
    return value.replace("\r\n", "\n").replace("\r", "\n")


def _number(value: str, column: str, integer: bool) -> int | float:
    """Convierte números finitos y verifica su dominio sin truncar."""
    if not re.fullmatch(
        r"[+-]?(?:[0-9]+(?:\.[0-9]*)?|\.[0-9]+)(?:[eE][+-]?[0-9]+)?", value
    ):
        raise ValueError("representación numérica inválida")
    number = Decimal(value)
    if not number.is_finite() or number < 0:
        raise ValueError("número negativo o no finito")
    if integer:
        if number != number.to_integral_value() or number > _MAX_INT:
            raise ValueError("entero fuera de dominio Int64")
        return int(number)
    if column.endswith(("_weight_lbs", "_reach_inches")) and number <= 0:
        raise ValueError("medida física no positiva")
    if column.endswith(("_str_acc", "_str_def", "_td_acc", "_td_def")) and number > 100:
        raise ValueError("porcentaje fuera de 0–100")
    result = float(number)
    if not math.isfinite(result) or (number != 0 and result == 0):
        raise ValueError("número fuera de dominio Float64")
    return result


def _date(value: str) -> pd.Timestamp:
    """Interpreta exclusivamente fechas ISO representables en nanosegundos."""
    if not re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}", value):
        raise ValueError("fecha no ISO")
    return pd.Timestamp(date.fromisoformat(value)).as_unit("ns")


def _boolean(value: str) -> bool:
    """Convierte el dominio textual 0/1."""
    if value not in {"0", "1"}:
        raise ValueError("booleano distinto de 0/1")
    return value == "1"


def _convert(series: pd.Series, dtype: str, parser: Callable) -> pd.Series:
    """Convierte una columna y contextualiza los errores de datos."""
    values = []
    for value in series:
        try:
            values.append(None if _missing(value) else parser(value))
        except (ValueError, OverflowError, InvalidOperation) as exc:
            raise ValueError(f"{series.name}: valor inválido {value!r}: {exc}") from exc
    return pd.Series(values, dtype=dtype, index=series.index, name=series.name)


def _height(value: str) -> float:
    """Convierte pies y pulgadas a centímetros sin redondear."""
    match = re.fullmatch(r"([0-9]+)'\s*([0-9]+)\"", value)
    if not match:
        raise ValueError("estatura no interpretable")
    feet, inches = map(int, match.groups())
    if inches > 11 or feet * 12 + inches <= 0:
        raise ValueError("estatura fuera de dominio")
    result = (feet * 12 + inches) * 2.54
    if not math.isfinite(result):
        raise ValueError("estatura fuera de dominio Float64")
    return result


def _finish_seconds(value: object) -> int | None:
    """Interpreta minutos y segundos; devuelve ausencia ante tiempo inválido."""
    if not isinstance(value, str):
        return None
    match = re.fullmatch(r"([0-9]+):([0-9]{2})", value)
    if not match:
        return None
    try:
        minutes, seconds = map(int, match.groups())
        total = minutes * 60 + seconds
        return total if seconds < 60 and total <= _MAX_INT else None
    except ValueError:
        return None


def _duration(fmt: object, round_number: object, seconds: object) -> int | None:
    """Resuelve duración histórica sin utilizar rounds_fought."""
    if not isinstance(fmt, str) or pd.isna(round_number) or pd.isna(seconds):
        return None
    r, t = int(round_number), int(seconds)
    if r < 1:
        return None
    if fmt == "No Time Limit":
        return t if r == 1 else None
    try:
        unlimited = re.fullmatch(r"Unlimited\s+Rnd\s+\(([0-9]+)\)", fmt)
        if unlimited:
            limit = int(unlimited[1]) * 60
            total = (r - 1) * limit + t
            return total if limit > 0 and t <= limit and total <= _MAX_INT else None
        finite = re.fullmatch(
            r"([0-9]+)\s+Rnd(?:\s*\+\s*([0-9]*)OT)?\s+\(([0-9]+(?:-[0-9]+)*)\)",
            fmt,
        )
        if not finite:
            return None
        regular, overtime, schedule = finite.groups()
        limits = [int(n) * 60 for n in schedule.split("-")]
        expected = int(regular) + (0 if overtime is None else int(overtime or "1"))
        if int(regular) < 1 or expected != len(limits) or min(limits) <= 0:
            return None
        if r > len(limits) or t > limits[r - 1]:
            return None
        total = sum(limits[: r - 1]) + t
        return total if total <= _MAX_INT else None
    except ValueError:
        return None


def _all_zero(frame: pd.DataFrame) -> pd.Series:
    """Exige presencia de todos los valores y que todos sean cero."""
    return (frame.notna().all(axis=1) & frame.eq(0).fillna(False).all(axis=1)).astype(
        "boolean"
    )


def transform_master(dataframe: pd.DataFrame) -> pd.DataFrame:
    """Tipifica MASTER y agrega 13 derivadas sin mutar ni persistir la entrada.

    El orquestador verifica los hashes contra el payload y las referencias.
    Se conserva el orden de filas; el orquestador ordena al publicar.
    """
    _validate(dataframe)
    source = dataframe.reset_index(drop=True)
    columns = {}
    for column, dtype in _MASTER_SCHEMA.items():
        if column in _IDS or column == "row_hash":
            columns[column] = _convert(source[column], dtype, lambda v: v)
        elif dtype == "string":
            columns[column] = _convert(source[column], dtype, _text)
        elif dtype == "datetime64[ns]":
            columns[column] = _convert(source[column], dtype, _date)
        elif dtype == "boolean":
            columns[column] = _convert(source[column], dtype, _boolean)
        else:
            columns[column] = _convert(
                source[column],
                dtype,
                lambda v, col=column, dt=dtype: _number(v, col, dt == "Int64"),
            )
    result = pd.DataFrame(columns)
    derived = {}
    for side in ("r", "b"):
        derived[f"{side}_height_cm"] = _convert(
            result[f"{side}_height"], "Float64", _height
        )
        derived[f"{side}_weight_kg"] = result[f"{side}_weight_lbs"] * 0.45359237
        reach = result[f"{side}_reach_inches"] * 2.54
        if any(not math.isfinite(v) for v in reach.dropna()):
            raise ValueError(
                f"{side}_reach_inches: conversión fuera de dominio Float64"
            )
        derived[f"{side}_reach_cm"] = reach
    finish = pd.Series(
        [_finish_seconds(v) for v in result["finish_time"]], dtype="Int64"
    )
    derived["finish_time_seconds"] = finish
    duration = pd.Series(
        [
            _duration(f, r, t)
            for f, r, t in zip(
                result["time_format"], result["finish_round"], finish, strict=True
            )
        ],
        dtype="Int64",
    )
    derived["fight_duration_seconds"] = duration
    derived["duration_unresolved"] = duration.isna().astype("boolean")
    stats = result[_STATS]
    zero = _all_zero(stats)
    derived["all_fight_stats_zero"] = zero
    derived["fight_stats_available"] = (
        result["rounds_fought"].gt(0).fillna(False) & ~zero & stats.notna().all(axis=1)
    ).astype("boolean")
    for side in ("r", "b"):
        derived[f"{side}_all_career_stats_zero"] = _all_zero(
            result[[f"{side}_{c}" for c in _CAREER]]
        )
    return pd.concat([result, pd.DataFrame(derived)], axis=1)
