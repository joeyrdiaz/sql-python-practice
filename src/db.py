"""Load the synthetic CSVs into an in-memory DuckDB connection."""

from __future__ import annotations

from pathlib import Path

import duckdb

ROOT = Path(__file__).resolve().parents[1]
DATA_DIR = ROOT / "data" / "generated"
TABLES = (
    "customers",
    "applications",
    "loans",
    "payments",
    "experiments",
    "assignments",
    "customer_months",
)


def data_dir() -> Path:
    return DATA_DIR


def connect(path: Path | None = None) -> duckdb.DuckDBPyConnection:
    """Return a DuckDB connection with every practice table registered.

    Dates are read as DATE. Missing application decision dates stay NULL.
    """
    folder = path or DATA_DIR
    missing = [name for name in TABLES if not (folder / f"{name}.csv").exists()]
    if missing:
        raise FileNotFoundError(
            "Missing generated tables: "
            + ", ".join(missing)
            + ". Run `python -m data.generate` or `make data` first."
        )
    con = duckdb.connect(database=":memory:")
    for name in TABLES:
        csv_path = (folder / f"{name}.csv").as_posix()
        # all_varchar + explicit casts would be noisy; DuckDB's auto detection
        # is enough if the generator writes ISO dates and empty fields.
        con.execute(
            f"""
            CREATE OR REPLACE TABLE {name} AS
            SELECT * FROM read_csv_auto(?, header=true, dateformat='%Y-%m-%d', nullstr='')
            """,
            [csv_path],
        )
    return con
