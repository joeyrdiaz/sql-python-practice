from __future__ import annotations

from datetime import date
from pathlib import Path

import pandas as pd

SNAPSHOT_MONTH = date(2024, 12, 1)


def _month_diff(start: date, end: date) -> int:
    return (end.year - start.year) * 12 + (end.month - start.month)


def solve(data_dir: Path) -> pd.DataFrame:
    loans = pd.read_csv(data_dir / "loans.csv", parse_dates=["originated_date", "charge_off_date"])
    pool = loans.loc[loans["term_months"] == 36].copy()
    pool["originated_date"] = pd.to_datetime(pool["originated_date"])
    pool["charge_off_date"] = pd.to_datetime(pool["charge_off_date"])
    pool = pool.loc[pool["originated_date"].dt.year.isin([2022, 2023])].copy()
    pool["vintage_year"] = pool["originated_date"].dt.year.astype(int)
    pool["orig_month"] = pool["originated_date"].dt.to_period("M").dt.to_timestamp().dt.date

    # A vintage year may report a month only when every loan in that year,
    # across grades, has had that many months to season.
    max_mob_by_year = {
        int(year): min(_month_diff(d, SNAPSHOT_MONTH) for d in group["orig_month"])
        for year, group in pool.groupby("vintage_year")
    }

    rows = []
    for (vintage_year, grade), group in pool.groupby(["vintage_year", "grade"], sort=True):
        n_loans = int(len(group))
        max_mob = max_mob_by_year[int(vintage_year)]
        charge_mobs = []
        for orig, co in zip(group["orig_month"], group["charge_off_date"]):
            if pd.isna(co):
                charge_mobs.append(None)
            else:
                co_month = date(int(co.year), int(co.month), 1)
                charge_mobs.append(_month_diff(orig, co_month))
        for mob in range(1, max_mob + 1):
            n_def = sum(m is not None and m <= mob for m in charge_mobs)
            rows.append(
                {
                    "vintage_year": int(vintage_year),
                    "grade": grade,
                    "month_on_book": mob,
                    "n_loans": n_loans,
                    "n_defaulted_by_month": int(n_def),
                    "cum_default_rate": round(n_def / n_loans, 4) if n_loans else None,
                }
            )
    out = pd.DataFrame(rows)
    return out.sort_values(["vintage_year", "grade", "month_on_book"]).reset_index(drop=True)
