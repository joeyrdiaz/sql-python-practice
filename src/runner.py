"""Discover and run practice solutions against the synthetic dataset."""

from __future__ import annotations

import importlib.util
from datetime import date, datetime
from pathlib import Path

import pandas as pd

from src.db import ROOT, connect, data_dir

PROBLEM_ROOTS = (
    ROOT / "sql",
    ROOT / "python",
    ROOT / "stats",
    ROOT / "metrics",
)


def find_problems(root: Path | None = None) -> list[Path]:
    """Return problem directories that contain a solution file, sorted by path."""
    bases = [root] if root is not None else list(PROBLEM_ROOTS)
    found: list[Path] = []
    for base in bases:
        if not base.exists():
            continue
        for path in sorted(base.rglob("*")):
            if path.is_dir() and _solution_file(path) is not None:
                found.append(path)
    return found


def _solution_file(problem_dir: Path) -> Path | None:
    sql = problem_dir / "solution.sql"
    py = problem_dir / "solution.py"
    if sql.exists():
        return sql
    if py.exists():
        return py
    return None


def run_solution(problem_dir: Path, con=None) -> pd.DataFrame:
    solution = _solution_file(problem_dir)
    if solution is None:
        raise FileNotFoundError(f"No solution.sql or solution.py in {problem_dir}")
    if solution.suffix == ".sql":
        own = con is None
        if own:
            con = connect()
        try:
            sql = solution.read_text()
            return con.execute(sql).df()
        finally:
            if own:
                con.close()
    return _run_python(solution)


def _run_python(solution: Path) -> pd.DataFrame:
    spec = importlib.util.spec_from_file_location(
        f"practice_{solution.parent.name}", solution
    )
    if spec is None or spec.loader is None:
        raise ImportError(f"Cannot import {solution}")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    if not hasattr(module, "solve"):
        raise AttributeError(
            f"{solution} must define solve(data_dir) -> pandas.DataFrame"
        )
    result = module.solve(data_dir())
    if not isinstance(result, pd.DataFrame):
        raise TypeError(f"{solution} solve() must return a pandas DataFrame")
    return result


def _is_date_like(value) -> bool:
    if isinstance(value, date) and not isinstance(value, datetime):
        return True
    if isinstance(value, datetime):
        return True
    return False


def normalize(df: pd.DataFrame) -> pd.DataFrame:
    """Make a frame comparable across SQL and pandas runs."""
    out = df.copy()
    out.columns = [str(c) for c in out.columns]
    for col in out.columns:
        if pd.api.types.is_datetime64_any_dtype(out[col]):
            out[col] = pd.to_datetime(out[col]).dt.strftime("%Y-%m-%d")
            continue
        sample = out[col].dropna()
        if len(sample) and all(_is_date_like(v) for v in sample.head(8)):
            out[col] = pd.to_datetime(out[col]).dt.strftime("%Y-%m-%d")
    return out.reset_index(drop=True)
