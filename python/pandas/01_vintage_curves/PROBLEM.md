# Cumulative default curves by vintage year and grade

## Problem

A 2023 vintage can look better than a 2022 vintage simply because it is younger. Build cumulative default curves for 36 month loans originated in 2022 and 2023, by grade, using months on book. Only report a month on book when every loan in that vintage year has had at least that many months to season by the 2024-12-31 snapshot.

## Input

- `loans.originated_date`, `loans.grade`, `loans.term_months`, `loans.charge_off_date`
- Keep 36 month loans with `originated_date` in 2022 or 2023
- Snapshot date: 2024-12-31
- Months on book from origination to snapshot for a loan is the integer month difference between the first of the origination month and 2024-12-01
- A vintage year's maximum reportable month on book is the minimum of those values in the year, which is 24 for 2022 and 12 for 2023

## Output

- One row per `vintage_year`, `grade`, and `month_on_book`
- `month_on_book` runs from 1 through that vintage year's maximum
- Columns, in this order: `vintage_year`, `grade`, `month_on_book`, `n_loans`, `n_defaulted_by_month`, `cum_default_rate`
- `n_loans` is the number of 36 month loans in that vintage year and grade (constant across months)
- `n_defaulted_by_month` counts loans whose charge off month is on or before this month on book. Month on book at charge off is the integer month difference between the first of the origination month and the first of the charge off month
- `cum_default_rate` is `n_defaulted_by_month / n_loans`, rounded to 4 decimal places
- Sort by `vintage_year`, `grade`, `month_on_book`

## Constraints

Python in `solution.py` with `solve(data_dir) -> pandas.DataFrame`. Read `loans.csv` from `data_dir`. Do not hard code the 24 and 12 cutoffs; derive them from the snapshot and the latest origination in each year.
