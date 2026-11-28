"""Motor Change Data Capture basado en snapshots.

Permite identificar registros nuevos, modificados,
eliminados y sin cambios mediante hashes SHA-256.

El modulo opera sobre DataFrames sin modificar los
datos originales ni acceder directamente a bases de datos.
"""

import hashlib
import json

import pandas as pd


def calculate_row_hash(row: dict[str, str]) -> str:
    """Calcula el hash SHA-256 determinista de un registro.

    Args:
        row: Diccionario con los campos originales del registro.

    Returns:
        Hash SHA-256 representado como una cadena hexadecimal
        de 64 caracteres.

    Raises:
        TypeError: Si los campos originales no son cadenas de texto.
    """
    filtered_row = {key: value for key, value in row.items() if key != "row_hash"}

    if not all(
        isinstance(key, str) and isinstance(value, str)
        for key, value in filtered_row.items()
    ):
        raise TypeError("Los nombres y valores de los campos deben ser cadenas.")

    serialized_row = json.dumps(
        filtered_row,
        sort_keys=True,
        ensure_ascii=False,
        separators=(",", ":"),
    )

    return hashlib.sha256(serialized_row.encode("utf-8")).hexdigest()


def _validate_primary_key(
    dataframe: pd.DataFrame,
    primary_key: str,
) -> None:
    """Valida la estructura y la llave natural del snapshot.

    Args:
        dataframe: DataFrame que se desea validar.
        primary_key: Nombre de la columna identificadora.

    Raises:
        ValueError: Si la estructura o la llave natural
            incumplen las reglas del motor CDC.
        TypeError: Si los nombres de columnas o los
            identificadores no son texto.
    """
    if not dataframe.columns.is_unique:
        raise ValueError("El DataFrame contiene columnas duplicadas.")

    if not all(isinstance(column, str) for column in dataframe.columns):
        raise TypeError("Los nombres de las columnas deben ser texto.")

    if any(not column.strip() for column in dataframe.columns):
        raise ValueError("El DataFrame contiene nombres de columnas vacios.")

    if primary_key == "row_hash":
        raise ValueError("row_hash no puede utilizarse como llave natural.")

    if primary_key not in dataframe.columns:
        raise ValueError(f"La llave natural '{primary_key}' no existe.")

    keys = dataframe[primary_key]

    if keys.empty:
        return

    if keys.isna().any():
        raise ValueError(f"La llave natural '{primary_key}' contiene nulos.")

    if not all(isinstance(value, str) for value in keys):
        raise TypeError(f"La llave natural '{primary_key}' debe ser texto.")

    if keys.str.strip().eq("").any():
        raise ValueError(f"La llave natural '{primary_key}' contiene valores vacios.")

    if keys.duplicated().any():
        raise ValueError(f"La llave natural '{primary_key}' contiene duplicados.")


def add_row_hashes(
    dataframe: pd.DataFrame,
    primary_key: str,
) -> pd.DataFrame:
    """Agrega un hash SHA-256 a cada registro del snapshot.

    Args:
        dataframe: DataFrame con los valores originales.
        primary_key: Nombre de la llave natural.

    Returns:
        Copia del DataFrame con la columna row_hash.

    Raises:
        ValueError: Si la estructura o la llave natural
            no son validas.
        TypeError: Si los campos originales no son texto.
    """
    _validate_primary_key(dataframe, primary_key)

    result = dataframe.copy(deep=True)

    records = result.to_dict(orient="records")

    hashes = [calculate_row_hash(record) for record in records]

    result["row_hash"] = pd.Series(
        hashes,
        index=result.index,
        dtype="string",
    )

    return result


def _validate_hashed_snapshot(
    dataframe: pd.DataFrame,
    primary_key: str,
) -> None:
    """Valida un snapshot previamente procesado.

    Args:
        dataframe: Snapshot con hashes por registro.
        primary_key: Nombre de la llave natural.

    Raises:
        ValueError: Si el snapshot no contiene hashes validos.
        TypeError: Si los hashes no son cadenas de texto.
    """
    _validate_primary_key(dataframe, primary_key)

    if "row_hash" not in dataframe.columns:
        raise ValueError("El snapshot no contiene la columna row_hash.")

    hashes = dataframe["row_hash"]

    if hashes.isna().any():
        raise ValueError("El snapshot contiene hashes nulos.")

    for row_hash in hashes:
        if not isinstance(row_hash, str):
            raise TypeError("Los hashes deben ser cadenas de texto.")

        if len(row_hash) != 64 or any(
            character not in "0123456789abcdef" for character in row_hash
        ):
            raise ValueError("El snapshot contiene hashes SHA-256 invalidos.")


def detect_changes(
    previous: pd.DataFrame,
    current: pd.DataFrame,
    primary_key: str,
) -> pd.DataFrame:
    """Detecta cambios entre dos snapshots mediante SHA-256.

    Args:
        previous: Snapshot anterior con hashes por registro.
        current: Snapshot actual con hashes por registro.
        primary_key: Nombre de la llave natural.

    Returns:
        DataFrame con record_id, change_type,
        previous_hash y current_hash.

    Raises:
        ValueError: Si los snapshots tienen estructuras
            incompatibles o hashes invalidos.
        TypeError: Si los identificadores o hashes
            no son cadenas de texto.
    """
    _validate_hashed_snapshot(previous, primary_key)
    _validate_hashed_snapshot(current, primary_key)

    if set(previous.columns) != set(current.columns):
        raise ValueError("Los snapshots tienen esquemas incompatibles.")

    previous_hashes = dict(
        zip(
            previous[primary_key],
            previous["row_hash"],
            strict=True,
        )
    )

    current_hashes = dict(
        zip(
            current[primary_key],
            current["row_hash"],
            strict=True,
        )
    )

    record_ids = sorted(previous_hashes.keys() | current_hashes.keys())

    changes = []

    for record_id in record_ids:
        previous_hash = previous_hashes.get(record_id)
        current_hash = current_hashes.get(record_id)

        if record_id not in previous_hashes:
            change_type = "INSERT"

        elif record_id not in current_hashes:
            change_type = "DELETE"

        elif previous_hash != current_hash:
            change_type = "UPDATE"

        else:
            change_type = "UNCHANGED"

        changes.append(
            {
                "record_id": record_id,
                "change_type": change_type,
                "previous_hash": previous_hash,
                "current_hash": current_hash,
            }
        )

    return pd.DataFrame(
        changes,
        columns=[
            "record_id",
            "change_type",
            "previous_hash",
            "current_hash",
        ],
        dtype=object,
    )
