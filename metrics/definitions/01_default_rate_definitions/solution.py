from __future__ import annotations

from pathlib import Path

import pandas as pd

GRADE_ORDER = ["A", "B", "C", "D", "E", "ALL"]


def solve(data_dir: Path) -> pd.DataFrame:
    loans = pd.read_csv(data_dir / "loans.csv", parse_dates=["originated_date"])
    payments = pd.read_csv(data_dir / "payments.csv", parse_dates=["payment_date"])
    cohort = loans.loc[
        (loans["originated_date"] >= "2023-01-01")
        & (loans["originated_date"] <= "2023-12-31"),
        ["loan_id", "grade", "default_flag"],
    ].copy()

    first_pay = (
        payments.sort_values(["loan_id", "payment_date", "payment_id"])
        .groupby("loan_id", as_index=False)
        .first()[["loan_id", "days_past_due"]]
        .rename(columns={"days_past_due": "first_dpd"})
    )
    ever_90 = (
        payments.loc[payments["days_past_due"] >= 90, ["loan_id"]]
        .drop_duplicates()
        .assign(ever_90=1)
    )
    flags = cohort.merge(first_pay, on="loan_id", how="left").merge(
        ever_90, on="loan_id", how="left"
    )
    flags["is_fpd"] = (flags["first_dpd"] >= 30).fillna(False).astype(int)
    flags["is_ever_90"] = flags["ever_90"].fillna(0).astype(int)
    flags["is_lifetime"] = flags["default_flag"].astype(int)

    def _summarize(frame: pd.DataFrame, grade: str) -> dict:
        n = int(len(frame))
        n_fpd = int(frame["is_fpd"].sum())
        n_ever = int(frame["is_ever_90"].sum())
        n_life = int(frame["is_lifetime"].sum())
        return {
            "grade": grade,
            "n_loans": n,
            "n_fpd": n_fpd,
            "fpd_rate": round(n_fpd / n, 4) if n else None,
            "n_ever_90": n_ever,
            "ever_90_rate": round(n_ever / n, 4) if n else None,
            "n_lifetime_default": n_life,
            "lifetime_default_rate": round(n_life / n, 4) if n else None,
        }

    rows = [_summarize(group, str(grade)) for grade, group in flags.groupby("grade")]
    rows.append(_summarize(flags, "ALL"))
    out = pd.DataFrame(rows)
    out["grade"] = pd.Categorical(out["grade"], categories=GRADE_ORDER, ordered=True)
    return out.sort_values("grade").reset_index(drop=True)
