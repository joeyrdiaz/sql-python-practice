# P02. Cohort payment retention

## Problem

A retention view asks a simple question: of the customers who started borrowing in a given year, what share still made a payment 1, 3, 6, and 12 months later? Build that table for customers whose first loan originated in 2022 or 2023. Month 0 is the calendar month of that first loan, and later months are counted forward from it in calendar months. A newer cohort has had less time to reach later months, so only report a month when the whole vintage year has reached it by the 2024-12-31 snapshot. This practices cohort construction in pandas: finding each customer's first event, measuring time in calendar months, counting distinct customers, and censoring months that are not fully observed.

## Input

- `loans`: `loan_id`, `customer_id`, `originated_date`
- `payments`: `payment_id`, `loan_id`, `payment_date`, `amount`
- A customer's first loan is the loan with the earliest `originated_date` for that `customer_id`
- Cohort year `first_loan_year` is the year of that first loan's `originated_date`. Keep 2022 and 2023
- Month 0 is the origination month of the first loan. `month_after_origination` is the integer difference in calendar months between the first loan's origination month and the payment month
- Snapshot date: 2024-12-31
- Months reached by a customer is the integer month difference between the first of the first loan's origination month and 2024-12-01. A vintage year has reached a month when the minimum of that value across the year's customers is at least that month

## Output

- One row per `first_loan_year` and `month_after_origination`, for months 0, 1, 3, 6, and 12, where the vintage year has reached that month
- Columns, in this order: `first_loan_year`, `month_after_origination`, `n_customers`, `n_with_payment`, `retention_rate`
- `n_customers` is the number of customers in that cohort year, constant across months
- `n_with_payment` is the number of those customers with at least one payment in that calendar month, on any of their loans. Several payments in the same month count once
- `retention_rate` is `n_with_payment / n_customers`, rounded to 4 decimal places
- Sort by `first_loan_year`, then `month_after_origination`

## Constraints

Python in `solution.py` with `solve(data_dir) -> pandas.DataFrame`. Read `loans.csv` and `payments.csv` from `data_dir`. Do not hard code the cohort sizes or which months are reportable; derive the completeness cutoff from the snapshot and the latest first loan month in each year.
