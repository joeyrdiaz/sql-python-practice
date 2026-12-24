from __future__ import annotations

from datetime import date
from pathlib import Path

import pandas as pd

SNAPSHOT_MONTH = date(2024, 12, 1)
COHORT_YEARS = (2022, 2023)
HORIZONS = (0, 1, 3, 6, 12)


def _month_diff(start: pd.Series, end: pd.Series | date) -> pd.Series:
    """Whole calendar months from the month of start to the month of end."""
    if isinstance(end, date):
        end_index = end.year * 12 + end.month
        return end_index - (start.dt.year * 12 + start.dt.month)
    return (end.dt.year - start.dt.year) * 12 + (end.dt.month - start.dt.month)


def solve(data_dir: Path) -> pd.DataFrame:
    loans = pd.read_csv(data_dir / "loans.csv", parse_dates=["originated_date"])
    payments = pd.read_csv(data_dir / "payments.csv", parse_dates=["payment_date"])

    # One row per customer: the earliest loan, with loan_id as a tiebreaker.
    first = (
        loans.sort_values(["customer_id", "originated_date", "loan_id"])
        .groupby("customer_id", as_index=False)
        .head(1)[["customer_id", "loan_id", "originated_date"]]
        .rename(columns={"loan_id": "first_loan_id", "originated_date": "first_orig_date"})
    )
    first["first_loan_year"] = first["first_orig_date"].dt.year.astype(int)
    cohort = first.loc[first["first_loan_year"].isin(COHORT_YEARS)].copy()

    # Months each customer has had by the snapshot, counted in calendar months.
    cohort["months_observed"] = _month_diff(cohort["first_orig_date"], SNAPSHOT_MONTH)

    # A vintage year may report a horizon only when every customer in that
    # year, including the latest first loan month, has reached it.
    max_horizon_by_year = cohort.groupby("first_loan_year")["months_observed"].min()

    # Any payment by the customer on any of their loans. Payments are attached
    # to customers through loans, since payments has no customer_id.
    customer_payments = payments.merge(
        loans[["loan_id", "customer_id"]], on="loan_id", how="inner"
    )[["customer_id", "loan_id", "payment_date"]]
    activity = customer_payments.merge(cohort, on="customer_id", how="inner")
    activity["month_after_origination"] = _month_diff(
        activity["first_orig_date"], activity["payment_date"]
    )

    # Distinct customers per cohort year and month, so several payments in one
    # calendar month still count once.
    paid = (
        activity.groupby(["first_loan_year", "month_after_origination"])["customer_id"]
        .nunique()
        .rename("n_with_payment")
    )

    rows = []
    for year, group in cohort.groupby("first_loan_year", sort=True):
        n_customers = int(group["customer_id"].nunique())
        for horizon in HORIZONS:
            if horizon > int(max_horizon_by_year.loc[year]):
                continue
            n_paid = int(paid.get((year, horizon), 0))
            rows.append(
                {
                    "first_loan_year": int(year),
                    "month_after_origination": int(horizon),
                    "n_customers": n_customers,
                    "n_with_payment": n_paid,
                    "retention_rate": round(n_paid / n_customers, 4) if n_customers else None,
                }
            )
    out = pd.DataFrame(rows)
    return out.sort_values(["first_loan_year", "month_after_origination"]).reset_index(drop=True)
