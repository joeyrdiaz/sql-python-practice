"""Integrity and reproducibility checks for the synthetic book."""

from __future__ import annotations

import pandas as pd

from data.generate import SEED, build
from src.db import TABLES, data_dir


def _read(name: str) -> pd.DataFrame:
    return pd.read_csv(data_dir() / f"{name}.csv")


def test_all_tables_are_present_and_nonempty():
    for name in TABLES:
        path = data_dir() / f"{name}.csv"
        assert path.exists(), path
        assert len(pd.read_csv(path)) > 0, name


def test_seed_42_matches_committed_csvs():
    built = build(SEED)
    for name in TABLES:
        committed = pd.read_csv(data_dir() / f"{name}.csv")
        regenerated = built[name].reset_index(drop=True)
        # Compare as strings so date parsing cannot mask a drift.
        left = committed.fillna("").astype(str)
        right = regenerated.fillna("").astype(str)
        pd.testing.assert_frame_equal(left, right, check_dtype=False)


def test_referential_integrity():
    customers = _read("customers")
    applications = _read("applications")
    loans = _read("loans")
    payments = _read("payments")
    assignments = _read("assignments")
    months = _read("customer_months")
    customer_ids = set(customers["customer_id"])
    loan_ids = set(loans["loan_id"])
    app_ids = set(applications["application_id"])
    assert set(applications["customer_id"]).issubset(customer_ids)
    assert set(loans["customer_id"]).issubset(customer_ids)
    assert set(loans["application_id"]).issubset(app_ids)
    assert set(payments["loan_id"]).issubset(loan_ids)
    assert set(assignments["customer_id"]).issubset(customer_ids)
    assert set(months["customer_id"]).issubset(customer_ids)
    assert loans["loan_id"].is_unique
    assert customers["customer_id"].is_unique
    assert applications["application_id"].is_unique
    assert payments["payment_id"].is_unique


def test_default_flag_matches_charged_off_status():
    loans = _read("loans")
    assert ((loans["status"] == "charged_off") == (loans["default_flag"] == 1)).all()
    charged = loans.loc[loans["status"] == "charged_off"]
    assert charged["charge_off_date"].notna().all()
    others = loans.loc[loans["status"] != "charged_off"]
    assert others["charge_off_date"].isna().all()


def test_line_increase_assignment_is_balanced():
    assignments = _read("assignments")
    main = assignments.loc[assignments["experiment_id"] == "line_increase_2024"]
    counts = main["variant"].value_counts()
    assert int(counts["control"]) == 200
    assert int(counts["treatment"]) == 200


def test_fees_reminder_assignment_is_imbalanced():
    assignments = _read("assignments")
    other = assignments.loc[assignments["experiment_id"] == "fees_reminder_2024"]
    counts = other["variant"].value_counts()
    assert int(counts["treatment"]) == 230
    assert int(counts["control"]) == 170


def test_silent_current_loans_were_planted():
    loans = _read("loans")
    payments = _read("payments")
    payments["payment_date"] = pd.to_datetime(payments["payment_date"])
    recent = set(
        payments.loc[
            payments["payment_date"].between("2024-11-01", "2024-12-31"), "loan_id"
        ]
    )
    eligible = loans.loc[
        (loans["status"] == "current")
        & (pd.to_datetime(loans["originated_date"]) <= "2024-10-31")
    ]
    silent = eligible.loc[~eligible["loan_id"].isin(recent)]
    assert len(silent) >= 18
