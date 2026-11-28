"""Funciones reutilizables para la auditoría de calidad de datos RAW."""

import hashlib
from pathlib import Path

import pandas as pd


def get_dimensions(df: pd.DataFrame) -> dict[str, int]:
    """Obtiene las dimensiones de un DataFrame.

    Args:
        df: DataFrame que se desea auditar.

    Returns:
        Diccionario con la cantidad de filas y columnas.
    """
    return {
        "rows": df.shape[0],
        "columns": df.shape[1],
    }


def validate_dimensions(
    df: pd.DataFrame,
    expected_rows: int,
    expected_columns: int,
) -> bool:
    """Valida las dimensiones de un DataFrame.

    Args:
        df: DataFrame que se desea validar.
        expected_rows: Cantidad esperada de filas.
        expected_columns: Cantidad esperada de columnas.

    Returns:
        True si las dimensiones coinciden; False en caso contrario.
    """
    dimensions = get_dimensions(df)

    return (
        dimensions["rows"] == expected_rows
        and dimensions["columns"] == expected_columns
    )


def validate_columns(
    df: pd.DataFrame,
    required_columns: list[str],
) -> list[str]:
    """Identifica las columnas requeridas que no están presentes.

    Args:
        df: DataFrame que se desea validar.
        required_columns: Lista de columnas obligatorias.

    Returns:
        Lista de columnas faltantes. Una lista vacía indica
        que todas las columnas requeridas están presentes.
    """
    return [column for column in required_columns if column not in df.columns]


def validate_natural_key(
    df: pd.DataFrame,
    key_column: str,
) -> dict[str, int | bool]:
    """Audita la validez de una llave natural.

    Args:
        df: DataFrame que se desea auditar.
        key_column: Nombre de la columna que contiene la llave.

    Returns:
        Diccionario con los valores nulos, vacíos, duplicados,
        identificadores únicos y la validez de la llave.

    Raises:
        ValueError: Si la columna indicada no existe.
    """
    if key_column not in df.columns:
        raise ValueError(f"La columna '{key_column}' no existe.")

    key = df[key_column]

    null_values = int(key.isna().sum())

    blank_mask = key.astype("string").str.strip().eq("").fillna(False)
    blank_values = int(blank_mask.sum())

    valid_keys = key[key.notna() & ~blank_mask]

    duplicate_values = int(valid_keys.duplicated().sum())
    unique_values = int(valid_keys.nunique())

    return {
        "null_values": null_values,
        "blank_values": blank_values,
        "duplicate_values": duplicate_values,
        "unique_values": unique_values,
        "is_valid": (null_values == 0 and blank_values == 0 and duplicate_values == 0),
    }


def count_duplicates(df: pd.DataFrame) -> int:
    """Cuenta los registros completamente duplicados.

    Args:
        df: DataFrame que se desea auditar.

    Returns:
        Cantidad de filas repetidas después de su primera aparición.
    """
    return int(df.duplicated().sum())


def get_missing_values(df: pd.DataFrame) -> pd.DataFrame:
    """Genera un reporte de valores faltantes por columna.

    Args:
        df: DataFrame que se desea auditar.

    Returns:
        DataFrame con la cantidad y porcentaje de valores
        faltantes y el porcentaje de completitud por columna.
    """
    total_rows = len(df)

    null_values = df.isna().sum()

    blank_values = df.apply(
        lambda column: column.astype("string").str.strip().eq("").fillna(False).sum()
    )

    missing_values = null_values + blank_values

    if total_rows == 0:
        missing_percentage = missing_values.astype(float)
        missing_percentage[:] = float("nan")
    else:
        missing_percentage = (missing_values / total_rows) * 100

    report = pd.DataFrame(
        {
            "null_values": null_values,
            "blank_values": blank_values,
            "missing_values": missing_values,
            "missing_percentage": missing_percentage.round(2),
            "completeness_percentage": (100 - missing_percentage).round(2),
        }
    )

    report.index.name = "column"

    return report.sort_values(
        by="missing_percentage",
        ascending=False,
    )


def calculate_completeness(
    df: pd.DataFrame,
) -> dict[str, int | float]:
    """Calcula la completitud global de un DataFrame.

    Args:
        df: DataFrame que se desea auditar.

    Returns:
        Diccionario con el total de celdas, valores faltantes,
        valores presentes y porcentaje de completitud.

    Raises:
        ValueError: Si el DataFrame no contiene celdas.
    """
    total_cells = int(df.size)

    if total_cells == 0:
        raise ValueError(
            "No se puede calcular la completitud de un DataFrame sin celdas."
        )

    missing_report = get_missing_values(df)

    missing_cells = int(missing_report["missing_values"].sum())

    present_cells = total_cells - missing_cells

    completeness = (present_cells / total_cells) * 100

    return {
        "total_cells": total_cells,
        "missing_cells": missing_cells,
        "present_cells": present_cells,
        "completeness_percentage": round(completeness, 2),
    }


def detect_all_zero_rows(
    df: pd.DataFrame,
    columns: list[str],
) -> pd.Series:
    """Identifica filas con todas las estadísticas en cero.

    Args:
        df: DataFrame que se desea auditar.
        columns: Columnas numéricas que se desean comprobar.

    Returns:
        Serie booleana que identifica las filas cuyos valores
        son exactamente cero en todas las columnas indicadas.

    Raises:
        ValueError: Si no se indican columnas, si alguna no
            existe o si contiene datos de tipo no numérico.
    """
    if not columns:
        raise ValueError("Se debe proporcionar al menos una columna.")

    missing_columns = validate_columns(df, columns)

    if missing_columns:
        raise ValueError(f"Columnas inexistentes: {missing_columns}")

    selected = df[columns]

    if not all(pd.api.types.is_numeric_dtype(selected[column]) for column in columns):
        raise ValueError("Todas las columnas deben ser numericas.")

    return selected.eq(0).fillna(False).all(axis=1)


def calculate_sha256(file_path: str | Path) -> str:
    """Calcula la huella SHA-256 de un archivo.

    Args:
        file_path: Ruta del archivo que se desea verificar.

    Returns:
        Huella SHA-256 representada como una cadena hexadecimal
        de 64 caracteres.

    Raises:
        FileNotFoundError: Si el archivo no existe.
        OSError: Si ocurre un problema durante su lectura.
    """
    path = Path(file_path)

    if not path.is_file():
        raise FileNotFoundError(f"Archivo no encontrado: {path}")

    sha256 = hashlib.sha256()

    with path.open("rb") as file:
        for chunk in iter(lambda: file.read(8192), b""):
            sha256.update(chunk)

    return sha256.hexdigest()


def validate_foreign_key(
    df: pd.DataFrame,
    column: str,
    reference_df: pd.DataFrame,
    reference_column: str,
    allow_null: bool = False,
) -> dict[str, int | bool]:
    """Valida las referencias entre dos DataFrames.

    Args:
        df: DataFrame que contiene la llave foranea.
        column: Columna que contiene las referencias.
        reference_df: DataFrame de referencia.
        reference_column: Columna de identificadores validos.
        allow_null: Indica si se permiten referencias nulas.

    Returns:
        Diccionario con referencias validas, huerfanas,
        nulas, vacias y el resultado de la validacion.

    Raises:
        ValueError: Si alguna columna indicada no existe.
    """
    if column not in df.columns:
        raise ValueError(f"La columna '{column}' no existe.")

    if reference_column not in reference_df.columns:
        raise ValueError(f"La columna '{reference_column}' no existe.")

    keys = df[column]
    reference_keys = reference_df[reference_column].dropna()

    null_mask = keys.isna()
    blank_mask = keys.astype("string").str.strip().eq("").fillna(False)

    present_mask = ~null_mask & ~blank_mask
    valid_mask = present_mask & keys.isin(reference_keys)
    orphan_mask = present_mask & ~keys.isin(reference_keys)

    null_count = int(null_mask.sum())
    blank_count = int(blank_mask.sum())
    orphan_count = int(orphan_mask.sum())

    return {
        "total_references": len(keys),
        "valid_references": int(valid_mask.sum()),
        "orphan_references": orphan_count,
        "null_references": null_count,
        "blank_references": blank_count,
        "is_valid": (
            orphan_count == 0 and blank_count == 0 and (allow_null or null_count == 0)
        ),
    }


def validate_winner_consistency(
    df: pd.DataFrame,
    winner_column: str = "winner_id",
    red_column: str = "r_fighter_id",
    blue_column: str = "b_fighter_id",
) -> pd.Series:
    """Identifica ganadores que no participaron en el combate.

    Args:
        df: DataFrame de combates.
        winner_column: Columna del ganador.
        red_column: Columna del peleador de esquina roja.
        blue_column: Columna del peleador de esquina azul.

    Returns:
        Serie booleana donde True indica una inconsistencia.

    Raises:
        ValueError: Si alguna columna requerida no existe.
    """
    required_columns = [
        winner_column,
        red_column,
        blue_column,
    ]

    missing_columns = validate_columns(df, required_columns)

    if missing_columns:
        raise ValueError(f"Columnas inexistentes: {missing_columns}")

    winner = df[winner_column]
    red = df[red_column]
    blue = df[blue_column]

    winner_present = winner.notna() & winner.astype("string").str.strip().ne("").fillna(
        False
    )

    matches_red = winner.eq(red).fillna(False)
    matches_blue = winner.eq(blue).fillna(False)

    return winner_present & ~(matches_red | matches_blue)


def detect_same_fighter(
    df: pd.DataFrame,
    red_column: str = "r_fighter_id",
    blue_column: str = "b_fighter_id",
) -> pd.Series:
    """Detecta peleadores registrados en ambas esquinas.

    Args:
        df: DataFrame de combates.
        red_column: Columna del peleador de esquina roja.
        blue_column: Columna del peleador de esquina azul.

    Returns:
        Serie booleana donde True indica el mismo peleador
        en ambas esquinas.

    Raises:
        ValueError: Si alguna columna requerida no existe.
    """
    missing_columns = validate_columns(
        df,
        [red_column, blue_column],
    )

    if missing_columns:
        raise ValueError(f"Columnas inexistentes: {missing_columns}")

    red = df[red_column]
    blue = df[blue_column]

    red_present = red.notna() & red.astype("string").str.strip().ne("").fillna(False)

    blue_present = blue.notna() & blue.astype("string").str.strip().ne("").fillna(False)

    return red_present & blue_present & red.eq(blue).fillna(False)


def validate_result_consistency(
    df: pd.DataFrame,
    result_column: str = "result_status",
    winner_column: str = "winner_id",
) -> pd.Series:
    """Identifica inconsistencias entre el resultado y el ganador.

    Args:
        df: DataFrame de combates.
        result_column: Columna del estado del resultado.
        winner_column: Columna del identificador del ganador.

    Returns:
        Serie booleana donde True indica una inconsistencia.

    Raises:
        ValueError: Si alguna columna requerida no existe.
    """
    missing_columns = validate_columns(
        df,
        [result_column, winner_column],
    )

    if missing_columns:
        raise ValueError(f"Columnas inexistentes: {missing_columns}")

    result = df[result_column]
    winner = df[winner_column]

    winner_present = winner.notna() & winner.astype("string").str.strip().ne("").fillna(
        False
    )

    valid_status = result.isin(["win", "draw", "no_contest"])

    win_without_winner = result.eq("win").fillna(False) & ~winner_present

    non_win_with_winner = result.isin(["draw", "no_contest"]) & winner_present

    blank_winner = winner.astype("string").str.strip().eq("").fillna(False)

    return ~valid_status | win_without_winner | non_win_with_winner | blank_winner
