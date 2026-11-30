"""Isolate native DuckDB failures from the Streamlit process."""

import io
import subprocess
import sys
from pathlib import Path

import pandas as pd

from .contract import DTYPES, SCHEMAS
from .provider import DataProvider

_WORKER = """
import sys
import duckdb
path, view = sys.argv[1:]
with duckdb.connect(path, read_only=True) as con:
    relation = con.sql('SELECT * FROM ' + view)
    table = relation.arrow().read_all()
    import pyarrow as pa
    with pa.ipc.new_stream(sys.stdout.buffer, table.schema) as writer:
        writer.write_table(table)
"""


class DuckDBProvider(DataProvider):
    def __init__(self, path, timeout=60):
        self.path = Path(path).resolve()
        self.timeout = timeout

    def _load(self, view):
        if not self.path.is_file():
            raise FileNotFoundError(self.path)
        result = subprocess.run(
            [sys.executable, "-c", _WORKER, str(self.path), view],
            capture_output=True,
            timeout=self.timeout,
            check=False,
        )
        if result.returncode:
            raise RuntimeError(
                f"DuckDB failed ({result.returncode}): "
                f"{result.stderr.decode(errors='replace')[-500:]}"
            )
        import pyarrow as pa

        table = pa.ipc.open_stream(io.BytesIO(result.stdout)).read_all()
        expected = {
            "VARCHAR": pa.string(),
            "BIGINT": pa.int64(),
            "INTEGER": pa.int32(),
            "DOUBLE": pa.float64(),
            "BOOLEAN": pa.bool_(),
            "DATE": pa.date32(),
        }
        schema = SCHEMAS[view]
        if set(table.column_names) != set(schema):
            raise ValueError(f"Invalid columns: {view}")
        for name, kind in schema.items():
            if table.schema.field(name).type != expected[kind]:
                raise ValueError(f"Invalid SQL type: {view}.{name}")
        frame = table.to_pandas(types_mapper=pd.ArrowDtype)
        for name, kind in schema.items():
            frame[name] = frame[name].astype(DTYPES[kind])
        return frame
