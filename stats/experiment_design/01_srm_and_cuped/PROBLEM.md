# SRM check and CUPED lift for the line increase test

## Problem

Before you quote a lift from `line_increase_2024`, check that the assignment is consistent with a 50/50 design, then estimate the treatment effect on monthly spend with and without CUPED. Use pre period spend as the covariate. The pre period is January through March 2024. The post period is April through June 2024.

## Input

- `assignments` for `experiment_id = 'line_increase_2024'`
- `customer_months.month`, `customer_months.spend`
- A customer is in the analyzed set if they have at least one pre month and at least one post month
- Pre and post spend are the customer's mean monthly spend in each window

## Output

- One row
- Columns, in this order:
  - `experiment_id`
  - `n_control_assigned`, `n_treatment_assigned`
  - `srm_p_value` (chi square goodness of fit against a 50/50 split on the assigned counts, 6 decimal places)
  - `srm_result` (`pass` if p is at least 0.001, otherwise `fail`)
  - `n_control_analyzed`, `n_treatment_analyzed`
  - `mean_post_control`, `mean_post_treatment` (2 decimal places)
  - `raw_lift` (treatment minus control mean post spend, 2 decimal places)
  - `raw_relative_lift` (raw lift divided by mean post control, 4 decimal places)
  - `theta` (pooled covariance of post and pre spend divided by the pooled variance of pre spend, 4 decimal places)
  - `cuped_lift` (difference in CUPED adjusted post means, 2 decimal places)
  - `cuped_relative_lift` (CUPED lift divided by mean post control, 4 decimal places)
- CUPED adjustment: `post_adj = post - theta * (pre - mean(pre))` with `mean(pre)` and `theta` computed on the analyzed set, pooled across variants

## Constraints

Python in `solution.py` with `solve(data_dir) -> pandas.DataFrame`. Do not hard code the lift. Use the assignment table for the SRM check, not the analyzed subset, so attrition is not confused with a broken randomizer.
