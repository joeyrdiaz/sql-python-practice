"""Build the Cedar Lane Lending synthetic dataset.

Everything is fictional and generated with a fixed seed (42). There is no
personal data, no employer data, and no connection to any real lender.
The snapshot date is 2024-12-31. Re-run this script to regenerate the CSVs
in data/generated/.
"""

from __future__ import annotations

from datetime import date, timedelta
from pathlib import Path

import numpy as np
import pandas as pd

SEED = 42
SNAPSHOT = date(2024, 12, 31)
N_CUSTOMERS = 400

STATES = ["TX", "CA", "NY", "FL", "IL", "GA", "OH", "NC", "PA", "AZ"]
STATE_P = np.array([0.18, 0.14, 0.11, 0.11, 0.09, 0.08, 0.08, 0.08, 0.07, 0.06])
SEGMENTS = ["prime", "near_prime", "subprime"]
CREDIT_BANDS = {
    "prime": "760_plus",
    "near_prime": "660_to_759",
    "subprime": "below_660",
}
CHANNELS = ["web", "partner", "phone"]
GRADES = ["A", "B", "C", "D", "E"]
# Typical lifetime default probability by grade, used only to simulate outcomes.
GRADE_DEFAULT_P = {"A": 0.04, "B": 0.08, "C": 0.15, "D": 0.24, "E": 0.36}
GRADE_RATE = {"A": 0.079, "B": 0.112, "C": 0.154, "D": 0.208, "E": 0.265}

OUT_DIR = Path(__file__).resolve().parent / "generated"


def _month_start(d: date) -> date:
    return date(d.year, d.month, 1)


def _add_months(d: date, months: int) -> date:
    year = d.year + (d.month - 1 + months) // 12
    month = (d.month - 1 + months) % 12 + 1
    day = min(d.day, [31, 29 if year % 4 == 0 and (year % 100 != 0 or year % 400 == 0) else 28,
                      31, 30, 31, 30, 31, 31, 30, 31, 30, 31][month - 1])
    return date(year, month, day)


def _choice(rng: np.random.Generator, options, size, p=None):
    return rng.choice(options, size=size, p=p)


def build(seed: int = SEED) -> dict[str, pd.DataFrame]:
    rng = np.random.default_rng(seed)

    # --- customers ---
    signup_offsets = rng.integers(0, 5 * 365, size=N_CUSTOMERS)
    signup_dates = [date(2020, 1, 1) + timedelta(days=int(x)) for x in signup_offsets]
    signup_dates = [min(d, date(2024, 6, 30)) for d in signup_dates]
    seg = _choice(rng, SEGMENTS, N_CUSTOMERS, p=[0.42, 0.35, 0.23])
    customers = pd.DataFrame(
        {
            "customer_id": np.arange(1001, 1001 + N_CUSTOMERS),
            "signup_date": signup_dates,
            "state": _choice(rng, STATES, N_CUSTOMERS, p=STATE_P),
            "segment": seg,
            "credit_band": [CREDIT_BANDS[s] for s in seg],
        }
    )

    # --- applications and loans ---
    applications = []
    loans = []
    app_id = 50001
    loan_id = 20001

    # Segment tends to map to grade, with some noise.
    grade_by_segment = {
        "prime": (["A", "B", "C"], [0.55, 0.35, 0.10]),
        "near_prime": (["B", "C", "D"], [0.35, 0.45, 0.20]),
        "subprime": (["C", "D", "E"], [0.25, 0.45, 0.30]),
    }

    for row in customers.itertuples(index=False):
        n_apps = int(rng.integers(1, 5))  # 1 to 4 applications
        last_app_day = row.signup_date
        for _ in range(n_apps):
            gap = int(rng.integers(10, 400))
            applied = last_app_day + timedelta(days=gap)
            last_app_day = applied
            if applied > date(2024, 12, 15):
                break
            channel = str(_choice(rng, CHANNELS, 1, p=[0.62, 0.25, 0.13])[0])
            requested = int(np.clip(rng.lognormal(mean=9.3, sigma=0.45), 1500, 40000))
            # Decision
            decline_p = {"prime": 0.12, "near_prime": 0.28, "subprime": 0.48}[row.segment]
            draw = float(rng.random())
            if draw < decline_p:
                decision = "declined"
            elif draw < decline_p + 0.07:
                decision = "withdrawn"
            else:
                decision = "approved"
            decision_date = applied + timedelta(days=int(rng.integers(0, 12)))
            if decision_date > SNAPSHOT:
                decision = "pending"
                decision_date = None
                approved_amount = None
            elif decision == "approved":
                approved_amount = int(requested * float(rng.uniform(0.85, 1.0)))
            else:
                approved_amount = None

            applications.append(
                {
                    "application_id": app_id,
                    "customer_id": int(row.customer_id),
                    "applied_date": applied,
                    "channel": channel,
                    "requested_amount": requested,
                    "decision": decision,
                    "decision_date": decision_date,
                    "approved_amount": approved_amount,
                }
            )

            originated = None
            if decision == "approved" and rng.random() > 0.12:  # some approved apps never take up
                orig_delay = int(rng.integers(0, 21))
                originated = decision_date + timedelta(days=orig_delay)
                if originated <= SNAPSHOT:
                    grades, gp = grade_by_segment[row.segment]
                    grade = str(_choice(rng, grades, 1, p=gp)[0])
                    term = int(_choice(rng, [36, 60], 1, p=[0.7, 0.3])[0])
                    amount = int(approved_amount)
                    rate = float(np.clip(GRADE_RATE[grade] + rng.normal(0, 0.008), 0.05, 0.36))
                    # Default outcome, with a first-payment-default slice.
                    p_def = GRADE_DEFAULT_P[grade]
                    is_default = rng.random() < p_def
                    is_fpd = bool(is_default and rng.random() < 0.18)
                    charge_off_date = None
                    status = "current"
                    if is_default:
                        if is_fpd:
                            months_to_co = int(rng.integers(2, 5))
                        else:
                            months_to_co = int(rng.integers(4, min(term, 24) + 1))
                        charge_off_date = _add_months(_month_start(originated), months_to_co)
                        if charge_off_date > SNAPSHOT:
                            charge_off_date = None
                            status = "current"
                            is_default = False
                        else:
                            status = "charged_off"
                    else:
                        # Some older loans are fully paid
                        last_sched = _add_months(_month_start(originated), term)
                        if last_sched <= SNAPSHOT and rng.random() < 0.75:
                            status = "fully_paid"
                    loans.append(
                        {
                            "loan_id": loan_id,
                            "application_id": app_id,
                            "customer_id": int(row.customer_id),
                            "originated_date": originated,
                            "amount": amount,
                            "term_months": term,
                            "grade": grade,
                            "interest_rate": round(rate, 4),
                            "status": status,
                            "default_flag": int(status == "charged_off"),
                            "charge_off_date": charge_off_date if status == "charged_off" else None,
                            "first_payment_default": int(is_fpd and status == "charged_off"),
                        }
                    )
                    loan_id += 1
            app_id += 1

    applications_df = pd.DataFrame(applications)
    loans_df = pd.DataFrame(loans)

    # --- payments ---
    payments = []
    payment_id = 300001
    for row in loans_df.itertuples(index=False):
        start = _add_months(_month_start(row.originated_date), 1)
        if row.status == "charged_off":
            end = row.charge_off_date
        elif row.status == "fully_paid":
            end = _add_months(_month_start(row.originated_date), int(row.term_months))
        else:
            end = SNAPSHOT
        if end is None or start > end:
            continue
        # Scheduled monthly payment (simple interest approximation).
        r_m = float(row.interest_rate) / 12.0
        n = int(row.term_months)
        if r_m == 0:
            pmt = row.amount / n
        else:
            pmt = row.amount * r_m * (1 + r_m) ** n / ((1 + r_m) ** n - 1)
        pmt = round(pmt, 2)

        dpd = 0
        month = start
        first = True
        while month <= end:
            if first and row.first_payment_default:
                dpd = int(_choice(rng, [30, 60], 1, p=[0.6, 0.4])[0])
            elif row.status == "charged_off" and row.charge_off_date is not None:
                months_left = (row.charge_off_date.year - month.year) * 12 + (
                    row.charge_off_date.month - month.month
                )
                if months_left <= 3:
                    dpd = min(120, dpd + 30) if dpd >= 30 else 30
                elif rng.random() < 0.2:
                    dpd = min(120, dpd + 30)
                else:
                    dpd = max(0, dpd - 30) if dpd >= 60 else 0
            else:
                # Current or paid: mostly on time, occasional late.
                if rng.random() < 0.08:
                    dpd = int(_choice(rng, [15, 30], 1, p=[0.7, 0.3])[0])
                else:
                    dpd = 0
            paid = 0.0 if (dpd >= 90 and rng.random() < 0.4) else pmt
            pay_day = int(rng.integers(1, 28))
            pay_date = date(month.year, month.month, pay_day)
            if pay_date > SNAPSHOT:
                break
            if row.status == "charged_off" and row.charge_off_date and pay_date > row.charge_off_date:
                break
            payments.append(
                {
                    "payment_id": payment_id,
                    "loan_id": int(row.loan_id),
                    "payment_date": pay_date,
                    "amount": round(float(paid), 2),
                    "days_past_due": int(dpd),
                }
            )
            payment_id += 1
            first = False
            month = _add_months(month, 1)

    payments_df = pd.DataFrame(payments)

    # Plant silent "current" loans: no payment in the last 60 days of the snapshot.
    # Window is 2024-11-01 through 2024-12-31 inclusive.
    window_start = date(2024, 11, 1)
    eligible = loans_df[
        (loans_df["status"] == "current")
        & (pd.to_datetime(loans_df["originated_date"]).dt.date <= date(2024, 10, 31))
    ]
    # Prefer loans that already have some payment history.
    eligible_ids = [
        int(i)
        for i in eligible["loan_id"]
        if int(i) in set(payments_df["loan_id"].astype(int))
    ]
    rng2 = np.random.default_rng(seed + 7)
    n_silent = min(18, len(eligible_ids))
    silent_ids = set(int(x) for x in rng2.choice(eligible_ids, size=n_silent, replace=False))
    pay_dates = pd.to_datetime(payments_df["payment_date"]).dt.date
    drop = payments_df["loan_id"].isin(silent_ids) & (pay_dates >= window_start)
    payments_df = payments_df.loc[~drop].reset_index(drop=True)

    # --- experiments ---
    experiments = pd.DataFrame(
        [
            {
                "experiment_id": "line_increase_2024",
                "name": "Credit line increase test",
                "start_date": date(2024, 4, 1),
                "end_date": date(2024, 6, 30),
                "metric": "monthly_spend",
            },
            {
                "experiment_id": "fees_reminder_2024",
                "name": "Fee reminder email test",
                "start_date": date(2024, 7, 1),
                "end_date": date(2024, 8, 31),
                "metric": "monthly_spend",
            },
        ]
    )

    # Balanced 200 / 200 assignment for the main experiment.
    customer_ids = customers["customer_id"].to_numpy()
    shuffled = customer_ids.copy()
    rng3 = np.random.default_rng(seed + 11)
    rng3.shuffle(shuffled)
    mid = N_CUSTOMERS // 2
    assign_rows = []
    for i, cid in enumerate(shuffled):
        variant = "treatment" if i < mid else "control"
        assign_rows.append(
            {
                "experiment_id": "line_increase_2024",
                "customer_id": int(cid),
                "variant": variant,
                "assigned_at": date(2024, 3, 28),
            }
        )
    # Second experiment is deliberately imbalanced, for an SRM backlog problem.
    shuffled2 = customer_ids.copy()
    rng4 = np.random.default_rng(seed + 13)
    rng4.shuffle(shuffled2)
    n_treat = 230
    for i, cid in enumerate(shuffled2):
        variant = "treatment" if i < n_treat else "control"
        assign_rows.append(
            {
                "experiment_id": "fees_reminder_2024",
                "customer_id": int(cid),
                "variant": variant,
                "assigned_at": date(2024, 6, 27),
            }
        )
    assignments = pd.DataFrame(assign_rows)

    # customer_months: spend for Jan 2024 to Aug 2024.
    # Pre period for line_increase: Jan to Mar. Post: Apr to Jun.
    # Treatment effect: +18 on monthly spend in the post window only.
    variant_map = {
        int(r.customer_id): r.variant
        for r in assignments[assignments["experiment_id"] == "line_increase_2024"].itertuples()
    }
    # Baseline spend correlates with segment.
    seg_map = dict(zip(customers["customer_id"], customers["segment"]))
    seg_base = {"prime": 420.0, "near_prime": 310.0, "subprime": 210.0}
    months = [
        date(2024, 1, 1),
        date(2024, 2, 1),
        date(2024, 3, 1),
        date(2024, 4, 1),
        date(2024, 5, 1),
        date(2024, 6, 1),
        date(2024, 7, 1),
        date(2024, 8, 1),
    ]
    cm_rows = []
    rng5 = np.random.default_rng(seed + 17)
    # One latent baseline per customer so CUPED has something to work with.
    customer_base = {}
    for cid in customers["customer_id"]:
        customer_base[int(cid)] = float(
            rng5.normal(seg_base[seg_map[cid]], 70.0)
        )
    for cid in customers["customer_id"]:
        base = customer_base[int(cid)]
        variant = variant_map[int(cid)]
        for m in months:
            noise = float(rng5.normal(0, 35.0))
            spend = base + noise
            if m >= date(2024, 4, 1) and m <= date(2024, 6, 30) and variant == "treatment":
                spend += 18.0
            # A little attrition: drop about 2% of post months.
            if m >= date(2024, 4, 1) and rng5.random() < 0.02:
                continue
            cm_rows.append(
                {
                    "customer_id": int(cid),
                    "month": m,
                    "spend": round(max(spend, 0.0), 2),
                    "logins": int(max(0, rng5.integers(0, 12) + (2 if variant == "treatment" and m >= date(2024, 4, 1) else 0))),
                }
            )
    customer_months = pd.DataFrame(cm_rows)

    # Normalize date columns to ISO strings for stable CSVs.
    def _dates(df: pd.DataFrame, cols: list[str]) -> pd.DataFrame:
        out = df.copy()
        for c in cols:
            if c in out.columns:
                out[c] = pd.to_datetime(out[c]).dt.strftime("%Y-%m-%d")
                # Keep pending applications' decision_date as empty, not NaT.
                out[c] = out[c].where(out[c] != "NaT", other=pd.NA)
        return out

    tables = {
        "customers": _dates(customers, ["signup_date"]),
        "applications": _dates(applications_df, ["applied_date", "decision_date"]),
        "loans": _dates(loans_df, ["originated_date", "charge_off_date"]),
        "payments": _dates(payments_df, ["payment_date"]),
        "experiments": _dates(experiments, ["start_date", "end_date"]),
        "assignments": _dates(assignments, ["assigned_at"]),
        "customer_months": _dates(customer_months, ["month"]),
    }
    return tables


def write_tables(tables: dict[str, pd.DataFrame], out_dir: Path = OUT_DIR) -> None:
    out_dir.mkdir(parents=True, exist_ok=True)
    for name, df in tables.items():
        path = out_dir / f"{name}.csv"
        df.to_csv(path, index=False)
        print(f"wrote {path.name} ({len(df)} rows)")


def main() -> None:
    tables = build(SEED)
    write_tables(tables)
    loans = tables["loans"]
    print(
        "loans by status:",
        loans["status"].value_counts().to_dict(),
        "default rate:",
        round(float(loans["default_flag"].mean()), 4),
        "silent planted: check via tests",
    )


if __name__ == "__main__":
    main()
