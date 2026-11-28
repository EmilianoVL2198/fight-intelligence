"""Pruebas unitarias del motor Change Data Capture."""

import pandas as pd
import pytest

from Utilidades.cdc import (
    add_row_hashes,
    calculate_row_hash,
    detect_changes,
)


def test_calculate_row_hash_length() -> None:
    """Comprueba la longitud y representacion hexadecimal."""
    row = {"fighter_id": "F001", "weight": "155"}

    result = calculate_row_hash(row)

    assert len(result) == 64
    assert all(c in "0123456789abcdef" for c in result)


def test_calculate_row_hash_deterministic() -> None:
    """Comprueba que el mismo registro produzca el mismo hash."""
    row = {"fighter_id": "F001", "weight": "155"}

    assert calculate_row_hash(row) == calculate_row_hash(row)


def test_calculate_row_hash_column_order() -> None:
    """Comprueba la independencia del orden de los campos."""
    row_a = {"fighter_id": "F001", "weight": "155"}
    row_b = {"weight": "155", "fighter_id": "F001"}

    assert calculate_row_hash(row_a) == calculate_row_hash(row_b)


def test_calculate_row_hash_changed_value() -> None:
    """Detecta modificaciones en los valores originales."""
    row_a = {"fighter_id": "F001", "weight": "155"}
    row_b = {"fighter_id": "F001", "weight": "160"}

    assert calculate_row_hash(row_a) != calculate_row_hash(row_b)


def test_calculate_row_hash_excludes_previous_hash() -> None:
    """Comprueba que row_hash no participe en el calculo."""
    row = {"fighter_id": "F001", "weight": "155"}

    row_with_hash = {
        **row,
        "row_hash": "hash_anterior",
    }

    assert calculate_row_hash(row) == calculate_row_hash(row_with_hash)


def test_calculate_row_hash_no_mutation() -> None:
    """Comprueba que el diccionario original no se modifique."""
    row = {
        "fighter_id": "F001",
        "weight": "155",
        "row_hash": "hash_anterior",
    }

    original = row.copy()

    calculate_row_hash(row)

    assert row == original


@pytest.mark.parametrize(
    "value_a,value_b",
    [
        ("155", "155.0"),
        ("155", " 155 "),
        ("", "NULL"),
        ("", "NA"),
        ("Orthodox", "orthodox"),
        ("José", "Jose"),
        ("001", "1"),
    ],
)
def test_calculate_row_hash_preserves_values(
    value_a: str,
    value_b: str,
) -> None:
    """Comprueba que no se normalicen los valores originales."""
    row_a = {"value": value_a}
    row_b = {"value": value_b}

    assert calculate_row_hash(row_a) != calculate_row_hash(row_b)


@pytest.mark.parametrize(
    "invalid_value",
    [155, 155.0, None, True],
)
def test_calculate_row_hash_invalid_type(
    invalid_value: object,
) -> None:
    """Rechaza valores que incumplen el contrato RAW."""
    with pytest.raises(TypeError):
        calculate_row_hash({"weight": invalid_value})


def test_calculate_row_hash_invalid_key() -> None:
    """Rechaza nombres de campos que no sean texto."""
    with pytest.raises(TypeError):
        calculate_row_hash({1: "155"})


def test_calculate_row_hash_empty_string() -> None:
    """Acepta cadenas vacias como valores originales."""
    row = {"fighter_id": "F001", "stance": ""}

    assert len(calculate_row_hash(row)) == 64


def test_calculate_row_hash_known_hash() -> None:
    """Comprueba un hash SHA-256 de referencia."""
    expected = "44136fa355b3678a1146ad16f7e8649e94fb4fc21fe77e8310c060f61caaff8a"

    assert calculate_row_hash({}) == expected


@pytest.mark.parametrize("dtype", ["string", "object", "str"])
def test_add_row_hashes_empty_snapshot(dtype: str) -> None:
    """Comprueba que los snapshots vacios sean aceptados."""
    dataframe = pd.DataFrame(
        {
            "fighter_id": pd.Series(dtype=dtype),
            "weight": pd.Series(dtype=dtype),
        }
    )

    original = dataframe.copy(deep=True)

    result = add_row_hashes(dataframe, "fighter_id")

    assert result.empty
    assert result.shape == (0, 3)
    assert result.columns.tolist() == [
        "fighter_id",
        "weight",
        "row_hash",
    ]

    pd.testing.assert_frame_equal(dataframe, original)


def test_add_row_hashes_dimensions() -> None:
    """Comprueba las dimensiones y columnas del resultado."""
    dataframe = pd.DataFrame(
        {
            "fighter_id": ["F001", "F002"],
            "weight": ["155", "170"],
        }
    )

    result = add_row_hashes(dataframe, "fighter_id")

    assert result.shape == (2, 3)
    assert result.columns.tolist() == [
        "fighter_id",
        "weight",
        "row_hash",
    ]


def test_add_row_hashes_correct_values() -> None:
    """Comprueba el hash individual de cada registro."""
    dataframe = pd.DataFrame(
        {
            "fighter_id": ["F001", "F002"],
            "weight": ["155", "170"],
        }
    )

    result = add_row_hashes(dataframe, "fighter_id")

    for index, row in dataframe.iterrows():
        expected = calculate_row_hash(row.to_dict())

        assert result.loc[index, "row_hash"] == expected


def test_add_row_hashes_no_mutation() -> None:
    """Comprueba que el DataFrame original permanezca intacto."""
    dataframe = pd.DataFrame(
        {
            "fighter_id": ["F001", "F002"],
            "weight": ["155", "170"],
        }
    )

    original = dataframe.copy(deep=True)

    result = add_row_hashes(dataframe, "fighter_id")

    pd.testing.assert_frame_equal(dataframe, original)

    pd.testing.assert_frame_equal(
        result.drop(columns="row_hash"),
        original,
    )

    assert result is not dataframe


def test_add_row_hashes_column_order() -> None:
    """Comprueba la independencia del orden de columnas."""
    dataframe = pd.DataFrame(
        {
            "fighter_id": ["F001", "F002"],
            "weight": ["155", "170"],
        }
    )

    reordered = dataframe[["weight", "fighter_id"]]

    first = add_row_hashes(dataframe, "fighter_id")
    second = add_row_hashes(reordered, "fighter_id")

    assert first["row_hash"].equals(second["row_hash"])


def test_add_row_hashes_recalculation() -> None:
    """Comprueba que los hashes puedan recalcularse."""
    dataframe = pd.DataFrame(
        {
            "fighter_id": ["F001"],
            "weight": ["155"],
        }
    )

    first = add_row_hashes(dataframe, "fighter_id")
    second = add_row_hashes(first, "fighter_id")

    pd.testing.assert_frame_equal(first, second)


def test_add_row_hashes_custom_index() -> None:
    """Comprueba que se conserve el indice original."""
    dataframe = pd.DataFrame(
        {
            "fighter_id": ["F001", "F002"],
            "weight": ["155", "170"],
        },
        index=[10, 25],
    )

    result = add_row_hashes(dataframe, "fighter_id")

    assert result.index.tolist() == [10, 25]

    assert result.loc[25, "row_hash"] == calculate_row_hash(dataframe.loc[25].to_dict())


def test_add_row_hashes_preserves_original_values() -> None:
    """Comprueba la preservacion de los valores RAW."""
    dataframe = pd.DataFrame(
        {
            "fighter_id": ["001", "002", "003", "004"],
            "weight": ["155.0", " 155 ", "", "NULL"],
            "stance": ["NA", "", "Orthodox", "Southpaw"],
        }
    )

    result = add_row_hashes(dataframe, "fighter_id")

    pd.testing.assert_frame_equal(
        result.drop(columns="row_hash"),
        dataframe,
    )


def test_add_row_hashes_missing_primary_key() -> None:
    """Rechaza snapshots sin la llave natural."""
    dataframe = pd.DataFrame(
        {
            "weight": ["155"],
        }
    )

    with pytest.raises(ValueError, match="no existe"):
        add_row_hashes(dataframe, "fighter_id")


def test_add_row_hashes_duplicate_primary_key() -> None:
    """Rechaza identificadores duplicados."""
    dataframe = pd.DataFrame(
        {
            "fighter_id": ["F001", "F001"],
            "weight": ["155", "170"],
        }
    )

    with pytest.raises(ValueError, match="duplicados"):
        add_row_hashes(dataframe, "fighter_id")


@pytest.mark.parametrize(
    "invalid_key",
    [None, pd.NA, float("nan")],
)
def test_add_row_hashes_null_primary_key(
    invalid_key: object,
) -> None:
    """Rechaza identificadores nulos."""
    dataframe = pd.DataFrame(
        {
            "fighter_id": ["F001", invalid_key],
        }
    )

    with pytest.raises(ValueError, match="nulos"):
        add_row_hashes(dataframe, "fighter_id")


@pytest.mark.parametrize(
    "invalid_key",
    ["", "   ", "\t", "\n"],
)
def test_add_row_hashes_blank_primary_key(
    invalid_key: str,
) -> None:
    """Rechaza identificadores vacios."""
    dataframe = pd.DataFrame(
        {
            "fighter_id": ["F001", invalid_key],
        }
    )

    with pytest.raises(ValueError, match="vacios"):
        add_row_hashes(dataframe, "fighter_id")


def test_add_row_hashes_numeric_primary_key() -> None:
    """Rechaza identificadores numericos."""
    dataframe = pd.DataFrame(
        {
            "fighter_id": [123],
        }
    )

    with pytest.raises(TypeError, match="debe ser texto"):
        add_row_hashes(dataframe, "fighter_id")


def test_add_row_hashes_reserved_primary_key() -> None:
    """Impide utilizar row_hash como llave natural."""
    dataframe = pd.DataFrame(
        {
            "row_hash": ["hash_anterior"],
        }
    )

    with pytest.raises(ValueError, match="llave natural"):
        add_row_hashes(dataframe, "row_hash")


def test_add_row_hashes_duplicate_columns() -> None:
    """Rechaza nombres de columnas duplicados."""
    dataframe = pd.DataFrame(
        [["F001", "F002"]],
        columns=["fighter_id", "fighter_id"],
    )

    with pytest.raises(ValueError, match="columnas duplicadas"):
        add_row_hashes(dataframe, "fighter_id")


def test_add_row_hashes_numeric_column_name() -> None:
    """Rechaza nombres de columnas numericos."""
    dataframe = pd.DataFrame(
        {
            "fighter_id": ["F001"],
            123: ["155"],
        }
    )

    with pytest.raises(TypeError, match="columnas deben ser texto"):
        add_row_hashes(dataframe, "fighter_id")


@pytest.mark.parametrize("column", ["", "   "])
def test_add_row_hashes_blank_column_name(
    column: str,
) -> None:
    """Rechaza encabezados vacios incluso sin registros."""
    dataframe = pd.DataFrame(columns=["fighter_id", column])

    with pytest.raises(ValueError, match="columnas vacios"):
        add_row_hashes(dataframe, "fighter_id")


def test_add_row_hashes_empty_without_schema() -> None:
    """Rechaza snapshots vacios sin esquema."""
    dataframe = pd.DataFrame()

    with pytest.raises(ValueError, match="no existe"):
        add_row_hashes(dataframe, "fighter_id")


@pytest.mark.parametrize(
    "invalid_value",
    [155, 155.0, None, True],
)
def test_add_row_hashes_invalid_field_value(
    invalid_value: object,
) -> None:
    """Rechaza campos que incumplen el contrato RAW."""
    dataframe = pd.DataFrame(
        {
            "fighter_id": ["F001"],
            "weight": [invalid_value],
        }
    )

    with pytest.raises(TypeError):
        add_row_hashes(dataframe, "fighter_id")


@pytest.fixture
def hashed_snapshot() -> pd.DataFrame:
    """Proporciona un snapshot valido para las pruebas CDC."""
    dataframe = pd.DataFrame(
        {
            "fighter_id": ["F001", "F002", "F003"],
            "weight": ["155", "170", "185"],
        }
    )

    return add_row_hashes(dataframe, "fighter_id")


@pytest.fixture
def empty_snapshot() -> pd.DataFrame:
    """Proporciona un snapshot vacio con esquema valido."""
    dataframe = pd.DataFrame(columns=["fighter_id", "weight"])

    return add_row_hashes(dataframe, "fighter_id")


def test_detect_changes_first_extraction(
    empty_snapshot: pd.DataFrame,
    hashed_snapshot: pd.DataFrame,
) -> None:
    """Clasifica todos los registros iniciales como INSERT."""
    result = detect_changes(
        empty_snapshot,
        hashed_snapshot,
        "fighter_id",
    )

    assert len(result) == 3
    assert result["change_type"].eq("INSERT").all()

    assert all(value is None for value in result["previous_hash"])

    expected = hashed_snapshot.set_index("fighter_id")["row_hash"].to_dict()

    assert result.set_index("record_id")["current_hash"].to_dict() == expected


def test_detect_changes_unchanged(
    hashed_snapshot: pd.DataFrame,
) -> None:
    """Clasifica snapshots identicos como UNCHANGED."""
    result = detect_changes(
        hashed_snapshot,
        hashed_snapshot.copy(deep=True),
        "fighter_id",
    )

    assert len(result) == 3
    assert result["change_type"].eq("UNCHANGED").all()

    assert result["previous_hash"].equals(result["current_hash"])


def test_detect_changes_mixed(
    hashed_snapshot: pd.DataFrame,
) -> None:
    """Comprueba las cuatro operaciones CDC simultaneas."""
    current = pd.DataFrame(
        {
            "fighter_id": ["F001", "F002", "F004"],
            "weight": ["155", "175", "205"],
        }
    )

    current = add_row_hashes(current, "fighter_id")

    result = detect_changes(
        hashed_snapshot,
        current,
        "fighter_id",
    )

    expected = {
        "F001": "UNCHANGED",
        "F002": "UPDATE",
        "F003": "DELETE",
        "F004": "INSERT",
    }

    actual = result.set_index("record_id")["change_type"].to_dict()

    assert len(result) == 4
    assert result["record_id"].is_unique
    assert actual == expected


def test_detect_changes_total_deletion(
    hashed_snapshot: pd.DataFrame,
    empty_snapshot: pd.DataFrame,
) -> None:
    """Clasifica todos los registros ausentes como DELETE."""
    result = detect_changes(
        hashed_snapshot,
        empty_snapshot,
        "fighter_id",
    )

    assert len(result) == 3
    assert result["change_type"].eq("DELETE").all()

    assert all(value is None for value in result["current_hash"])

    expected = hashed_snapshot.set_index("fighter_id")["row_hash"].to_dict()

    assert result.set_index("record_id")["previous_hash"].to_dict() == expected


def test_detect_changes_both_empty(
    empty_snapshot: pd.DataFrame,
) -> None:
    """Devuelve un resultado vacio con esquema valido."""
    result = detect_changes(
        empty_snapshot,
        empty_snapshot.copy(deep=True),
        "fighter_id",
    )

    assert result.empty
    assert result.shape == (0, 4)

    assert result.columns.tolist() == [
        "record_id",
        "change_type",
        "previous_hash",
        "current_hash",
    ]


@pytest.mark.parametrize(
    "schema_change",
    ["added", "removed", "renamed"],
)
def test_detect_changes_incompatible_schema(
    hashed_snapshot: pd.DataFrame,
    schema_change: str,
) -> None:
    """Rechaza cambios incompatibles de esquema."""
    current = hashed_snapshot.drop(columns="row_hash").copy()

    if schema_change == "added":
        current["stance"] = "Orthodox"

    elif schema_change == "removed":
        current = current.drop(columns="weight")

    else:
        current = current.rename(columns={"weight": "weight_lbs"})

    current = add_row_hashes(current, "fighter_id")

    with pytest.raises(
        ValueError,
        match="esquemas incompatibles",
    ):
        detect_changes(
            hashed_snapshot,
            current,
            "fighter_id",
        )


@pytest.mark.parametrize(
    "reorder",
    ["columns", "rows", "both"],
)
def test_detect_changes_different_order(
    hashed_snapshot: pd.DataFrame,
    reorder: str,
) -> None:
    """Comprueba la independencia del orden de entrada."""
    current = hashed_snapshot.drop(columns="row_hash").copy()

    if reorder in ("columns", "both"):
        current = current[["weight", "fighter_id"]]

    if reorder in ("rows", "both"):
        current = current.iloc[::-1]

    current = add_row_hashes(current, "fighter_id")

    result = detect_changes(
        hashed_snapshot,
        current,
        "fighter_id",
    )

    assert len(result) == 3
    assert result["change_type"].eq("UNCHANGED").all()

    assert result["previous_hash"].equals(result["current_hash"])


@pytest.mark.parametrize(
    "side",
    ["previous", "current"],
)
@pytest.mark.parametrize(
    "invalid_case,expected_error",
    [
        ("missing", ValueError),
        ("duplicate", ValueError),
        ("null", ValueError),
        ("empty", ValueError),
        ("whitespace", ValueError),
        ("numeric", TypeError),
    ],
)
def test_detect_changes_invalid_primary_key(
    hashed_snapshot: pd.DataFrame,
    side: str,
    invalid_case: str,
    expected_error: type[Exception],
) -> None:
    """Rechaza llaves invalidas en cualquiera de los snapshots."""
    invalid = hashed_snapshot.copy(deep=True)

    if invalid_case == "missing":
        invalid = invalid.drop(columns="fighter_id")

    else:
        invalid["fighter_id"] = invalid["fighter_id"].astype(object)

        invalid_values = {
            "duplicate": "F002",
            "null": None,
            "empty": "",
            "whitespace": "   ",
            "numeric": 123,
        }

        invalid.loc[
            invalid.index[0],
            "fighter_id",
        ] = invalid_values[invalid_case]

    previous = invalid if side == "previous" else hashed_snapshot

    current = invalid if side == "current" else hashed_snapshot

    with pytest.raises(expected_error):
        detect_changes(
            previous,
            current,
            "fighter_id",
        )


@pytest.mark.parametrize(
    "side",
    ["previous", "current"],
)
def test_detect_changes_missing_hash_column(
    hashed_snapshot: pd.DataFrame,
    side: str,
) -> None:
    """Rechaza snapshots sin la columna row_hash."""
    invalid = hashed_snapshot.drop(columns="row_hash")

    previous = invalid if side == "previous" else hashed_snapshot

    current = invalid if side == "current" else hashed_snapshot

    with pytest.raises(
        ValueError,
        match="columna row_hash",
    ):
        detect_changes(
            previous,
            current,
            "fighter_id",
        )


@pytest.mark.parametrize(
    "side",
    ["previous", "current"],
)
@pytest.mark.parametrize(
    "invalid_hash,expected_error",
    [
        (None, ValueError),
        (pd.NA, ValueError),
        (float("nan"), ValueError),
        ("", ValueError),
        ("a" * 63, ValueError),
        ("a" * 65, ValueError),
        ("g" * 64, ValueError),
        ("A" * 64, ValueError),
        (123, TypeError),
        (True, TypeError),
    ],
)
def test_detect_changes_invalid_hash(
    hashed_snapshot: pd.DataFrame,
    side: str,
    invalid_hash: object,
    expected_error: type[Exception],
) -> None:
    """Rechaza hashes nulos, invalidos o de tipo incorrecto."""
    invalid = hashed_snapshot.copy(deep=True)

    invalid["row_hash"] = invalid["row_hash"].astype(object)

    invalid.loc[
        invalid.index[0],
        "row_hash",
    ] = invalid_hash

    previous = invalid if side == "previous" else hashed_snapshot

    current = invalid if side == "current" else hashed_snapshot

    with pytest.raises(expected_error):
        detect_changes(
            previous,
            current,
            "fighter_id",
        )


def test_detect_changes_exact_hashes(
    hashed_snapshot: pd.DataFrame,
) -> None:
    """Comprueba la correspondencia exacta de ambos hashes."""
    current = pd.DataFrame(
        {
            "fighter_id": ["F001", "F002", "F004"],
            "weight": ["155", "175", "205"],
        }
    )

    current = add_row_hashes(current, "fighter_id")

    result = detect_changes(
        hashed_snapshot,
        current,
        "fighter_id",
    )

    previous_hashes = hashed_snapshot.set_index("fighter_id")["row_hash"].to_dict()

    current_hashes = current.set_index("fighter_id")["row_hash"].to_dict()

    expected_ids = previous_hashes.keys() | current_hashes.keys()

    assert set(result["record_id"]) == expected_ids
    assert result["record_id"].is_unique

    for row in result.itertuples(index=False):
        assert row.previous_hash == previous_hashes.get(row.record_id)

        assert row.current_hash == current_hashes.get(row.record_id)


def test_detect_changes_no_mutation(
    hashed_snapshot: pd.DataFrame,
) -> None:
    """Comprueba que ambos snapshots permanezcan intactos."""
    current = pd.DataFrame(
        {
            "fighter_id": ["F001", "F002", "F004"],
            "weight": ["155", "175", "205"],
        }
    )

    current = add_row_hashes(current, "fighter_id")

    previous_original = hashed_snapshot.copy(deep=True)
    current_original = current.copy(deep=True)

    detect_changes(
        hashed_snapshot,
        current,
        "fighter_id",
    )

    pd.testing.assert_frame_equal(
        hashed_snapshot,
        previous_original,
    )

    pd.testing.assert_frame_equal(
        current,
        current_original,
    )


def test_detect_changes_output_columns(
    hashed_snapshot: pd.DataFrame,
) -> None:
    """Comprueba los nombres y orden de las columnas."""
    result = detect_changes(
        hashed_snapshot,
        hashed_snapshot,
        "fighter_id",
    )

    assert result.columns.tolist() == [
        "record_id",
        "change_type",
        "previous_hash",
        "current_hash",
    ]


def test_detect_changes_count_consistency(
    hashed_snapshot: pd.DataFrame,
) -> None:
    """Comprueba las relaciones de consistencia del CDC."""
    current = pd.DataFrame(
        {
            "fighter_id": ["F001", "F002", "F004", "F005"],
            "weight": ["155", "175", "205", "145"],
        }
    )

    current = add_row_hashes(current, "fighter_id")

    result = detect_changes(
        hashed_snapshot,
        current,
        "fighter_id",
    )

    counts = result["change_type"].value_counts()

    p = len(hashed_snapshot)
    c = len(current)

    i = counts.get("INSERT", 0)
    u = counts.get("UPDATE", 0)
    d = counts.get("DELETE", 0)
    s = counts.get("UNCHANGED", 0)

    assert c == p + i - d
    assert c == i + u + s
    assert p == u + d + s
    assert len(result) == i + u + d + s


def test_detect_changes_trusts_existing_hashes(
    hashed_snapshot: pd.DataFrame,
) -> None:
    """Comprueba que detect_changes no recalcule los hashes."""
    current = hashed_snapshot.copy(deep=True)

    current.loc[
        current.index[0],
        "weight",
    ] = "999"

    result = detect_changes(
        hashed_snapshot,
        current,
        "fighter_id",
    )

    assert result["change_type"].eq("UNCHANGED").all()
