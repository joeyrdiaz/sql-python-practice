"""Run every worked solution and check it against expected.csv plus invariants."""

from __future__ import annotations

from datetime import date
from pathlib import Path

import pandas as pd
import pytest

from src.db import connect, data_dir
from src.runner import find_problems, normalize, run_solution

SNAPSHOT = date(2024, 12, 31)


def _expected_path(problem_dir: Path) -> Path:
    return problem_dir / "expected.csv"


def _read_expected(problem_dir: Path) -> pd.DataFrame:
    path = _expected_path(problem_dir)
    assert path.exists(), f"Missing {path}"
    return pd.read_csv(path)


def _assert_frame_equal(actual: pd.DataFrame, expected: pd.DataFrame, problem: str):
    left = normalize(actual)
    right = normalize(expected)
    # Numeric columns: compare as floats with a tight tolerance after rounding in the solution.
    for col in left.columns:
        if col not in right.columns:
            continue
        if pd.api.types.is_numeric_dtype(left[col]) or pd.api.types.is_numeric_dtype(right[col]):
            left[col] = pd.to_numeric(left[col], errors="coerce")
            right[col] = pd.to_numeric(right[col], errors="coerce")
        else:
            left[col] = left[col].astype(str).where(left[col].notna(), other=None)
            right[col] = right[col].astype(str).where(right[col].notna(), other=None)
    assert list(left.columns) == list(right.columns), problem
    assert len(left) == len(right), f"{problem}: {len(left)} vs {len(right)} rows"
    pd.testing.assert_frame_equal(left, right, check_dtype=False, atol=1e-6, rtol=0)


@pytest.mark.parametrize("problem_dir", find_problems(), ids=lambda p: p.name)
def test_solution_matches_expected(problem_dir: Path):
    actual = run_solution(problem_dir)
    expected = _read_expected(problem_dir)
    _assert_frame_equal(actual, expected, problem_dir.name)


def test_at_least_five_worked_solutions():
    assert len(find_problems()) >= 5


def test_rolling_default_rate_is_loan_weighted():
    problem = next(p for p in find_problems() if p.name == "01_rolling_default_rate")
    result = run_solution(problem)
    # Recompute one trailing rate from loans and compare.
    con = connect()
    try:
        raw = con.execute(
            """
            SELECT
                grade,
                CAST(date_trunc('month', originated_date) AS DATE) AS origination_month,
                COUNT(*) AS originations,
                SUM(default_flag) AS defaults
            FROM loans
            WHERE originated_date >= DATE '2023-01-01'
              AND originated_date < DATE '2025-01-01'
            GROUP BY 1, 2
            """
        ).df()
    finally:
        con.close()
    raw["origination_month"] = pd.to_datetime(raw["origination_month"]).dt.date
    sample = result.loc[
        (result["grade"] == "C") & (pd.to_datetime(result["origination_month"]) == "2024-06-01")
    ]
    assert len(sample) == 1
    months = {date(2024, 4, 1), date(2024, 5, 1), date(2024, 6, 1)}
    window = raw.loc[
        (raw["grade"] == "C") & (raw["origination_month"].isin(months))
    ]
    # The spine may include a month with zero originations; treat missing months as zero.
    defaults = int(window["defaults"].sum())
    originations = int(window["originations"].sum())
    expected_rate = round(defaults / originations, 4)
    actual_rate = float(sample["trailing_3m_default_rate"].iloc[0])
    assert actual_rate == expected_rate
    assert list(result.columns) == [
        "grade",
        "origination_month",
        "originations",
        "defaults",
        "default_rate",
        "trailing_3m_default_rate",
    ]
    assert pd.to_datetime(result["origination_month"]).min() == pd.Timestamp("2023-03-01")


def test_silent_loans_anti_join_is_complete():
    problem = next(p for p in find_problems() if p.name == "01_silent_current_loans")
    result = run_solution(problem)
    loans = pd.read_csv(data_dir() / "loans.csv", parse_dates=["originated_date"])
    payments = pd.read_csv(data_dir() / "payments.csv", parse_dates=["payment_date"])
    recent = set(
        payments.loc[
            payments["payment_date"].between("2024-11-01", "2024-12-31"), "loan_id"
        ]
    )
    eligible = loans.loc[
        (loans["status"] == "current")
        & (loans["originated_date"] <= "2024-10-31")
    ]
    expected_ids = set(eligible.loc[~eligible["loan_id"].isin(recent), "loan_id"])
    assert set(result["loan_id"]) == expected_ids
    assert result["loan_id"].is_unique
    assert len(result) >= 18


def test_vintage_curves_are_seasoned_and_nondecreasing():
    problem = next(p for p in find_problems() if p.name == "01_vintage_curves")
    result = run_solution(problem)
    y2022 = result.loc[result["vintage_year"] == 2022]
    y2023 = result.loc[result["vintage_year"] == 2023]
    assert y2022["month_on_book"].max() == 24
    assert y2023["month_on_book"].max() == 12
    for _, group in result.groupby(["vintage_year", "grade"]):
        rates = group.sort_values("month_on_book")["cum_default_rate"].tolist()
        assert rates == sorted(rates)
        assert group["n_loans"].nunique() == 1


def test_srm_uses_assignments_and_cuped_is_finite():
    problem = next(p for p in find_problems() if p.name == "01_srm_and_cuped")
    result = run_solution(problem)
    row = result.iloc[0]
    assert row["experiment_id"] == "line_increase_2024"
    assert int(row["n_control_assigned"]) == 200
    assert int(row["n_treatment_assigned"]) == 200
    assert float(row["srm_p_value"]) == 1.0
    assert row["srm_result"] == "pass"
    assert int(row["n_control_analyzed"]) + int(row["n_treatment_analyzed"]) <= 400
    assert 0.5 < float(row["theta"]) < 1.2
    assert abs(float(row["cuped_lift"]) - 18.0) < 6.0


def test_default_definitions_all_row_is_the_sum():
    problem = next(p for p in find_problems() if p.name == "01_default_rate_definitions")
    result = run_solution(problem)
    grades = result.loc[result["grade"] != "ALL"]
    total = result.loc[result["grade"] == "ALL"].iloc[0]
    assert int(total["n_loans"]) == int(grades["n_loans"].sum())
    assert int(total["n_fpd"]) == int(grades["n_fpd"].sum())
    assert int(total["n_ever_90"]) == int(grades["n_ever_90"].sum())
    assert int(total["n_lifetime_default"]) == int(grades["n_lifetime_default"].sum())
    # Payment based FPD should be at least as large as a charge-off-only FPD flag
    # would be, and lifetime default should not exceed the cohort size.
    assert int(total["n_lifetime_default"]) <= int(total["n_loans"])
    assert int(total["n_fpd"]) >= 1
