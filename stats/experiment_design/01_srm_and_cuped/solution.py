from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd
from scipy.stats import chisquare


EXPERIMENT = "line_increase_2024"
PRE_MONTHS = {"2024-01-01", "2024-02-01", "2024-03-01"}
POST_MONTHS = {"2024-04-01", "2024-05-01", "2024-06-01"}


def solve(data_dir: Path) -> pd.DataFrame:
    assignments = pd.read_csv(data_dir / "assignments.csv")
    months = pd.read_csv(data_dir / "customer_months.csv")
    assigned = assignments.loc[assignments["experiment_id"] == EXPERIMENT].copy()
    n_control = int((assigned["variant"] == "control").sum())
    n_treatment = int((assigned["variant"] == "treatment").sum())
    expected = [0.5 * (n_control + n_treatment)] * 2
    _, p_value = chisquare([n_control, n_treatment], f_exp=expected)
    srm_result = "pass" if p_value >= 0.001 else "fail"

    months = months.copy()
    months["month"] = pd.to_datetime(months["month"]).dt.strftime("%Y-%m-%d")
    pre = (
        months.loc[months["month"].isin(PRE_MONTHS)]
        .groupby("customer_id", as_index=False)["spend"]
        .mean()
        .rename(columns={"spend": "pre"})
    )
    post = (
        months.loc[months["month"].isin(POST_MONTHS)]
        .groupby("customer_id", as_index=False)["spend"]
        .mean()
        .rename(columns={"spend": "post"})
    )
    analyzed = assigned.merge(pre, on="customer_id").merge(post, on="customer_id")
    n_control_analyzed = int((analyzed["variant"] == "control").sum())
    n_treatment_analyzed = int((analyzed["variant"] == "treatment").sum())

    mean_post_control = float(analyzed.loc[analyzed["variant"] == "control", "post"].mean())
    mean_post_treatment = float(analyzed.loc[analyzed["variant"] == "treatment", "post"].mean())
    raw_lift = mean_post_treatment - mean_post_control
    raw_relative_lift = raw_lift / mean_post_control

    pre_vals = analyzed["pre"].to_numpy(dtype=float)
    post_vals = analyzed["post"].to_numpy(dtype=float)
    theta = float(np.cov(post_vals, pre_vals, ddof=1)[0, 1] / np.var(pre_vals, ddof=1))
    pre_mean = float(pre_vals.mean())
    analyzed = analyzed.copy()
    analyzed["post_adj"] = analyzed["post"] - theta * (analyzed["pre"] - pre_mean)
    cuped_lift = float(
        analyzed.loc[analyzed["variant"] == "treatment", "post_adj"].mean()
        - analyzed.loc[analyzed["variant"] == "control", "post_adj"].mean()
    )
    cuped_relative_lift = cuped_lift / mean_post_control

    return pd.DataFrame(
        [
            {
                "experiment_id": EXPERIMENT,
                "n_control_assigned": n_control,
                "n_treatment_assigned": n_treatment,
                "srm_p_value": round(float(p_value), 6),
                "srm_result": srm_result,
                "n_control_analyzed": n_control_analyzed,
                "n_treatment_analyzed": n_treatment_analyzed,
                "mean_post_control": round(mean_post_control, 2),
                "mean_post_treatment": round(mean_post_treatment, 2),
                "raw_lift": round(raw_lift, 2),
                "raw_relative_lift": round(raw_relative_lift, 4),
                "theta": round(theta, 4),
                "cuped_lift": round(cuped_lift, 2),
                "cuped_relative_lift": round(cuped_relative_lift, 4),
            }
        ]
    )
