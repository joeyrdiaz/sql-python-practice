# First payment default, ever 90 DPD, and lifetime default

## Problem

"Default rate" is not one number. For loans originated in 2023, compute three related rates by grade and for the book as a whole, each from a written definition, not from a precomputed flag alone.

## Input

- `loans.loan_id`, `loans.grade`, `loans.originated_date`, `loans.default_flag`
- `payments.loan_id`, `payments.payment_date`, `payments.days_past_due`
- Cohort: `originated_date` from 2023-01-01 through 2023-12-31

## Definitions

- First payment default (FPD): the earliest payment row for the loan (by `payment_date`, then `payment_id`) has `days_past_due` of 30 or more. Loans with no payments are not FPD.
- Ever 90 DPD: any payment on the loan has `days_past_due` of 90 or more.
- Lifetime default: `default_flag = 1` (the loan has already charged off by the 2024-12-31 snapshot).

## Output

- One row per grade, plus a final row with `grade = 'ALL'`
- Columns, in this order: `grade`, `n_loans`, `n_fpd`, `fpd_rate`, `n_ever_90`, `ever_90_rate`, `n_lifetime_default`, `lifetime_default_rate`
- Rates are the counts divided by `n_loans`, rounded to 4 decimal places
- Sort grades A through E, then `ALL`

## Constraints

Python in `solution.py` with `solve(data_dir) -> pandas.DataFrame`. Derive FPD and ever 90 from `payments`. You may use `default_flag` for lifetime default. Do not use `loans.first_payment_default`; that column is a data building artifact and is not identical to the payment based FPD definition (some loans miss the first payment badly and later cure).
