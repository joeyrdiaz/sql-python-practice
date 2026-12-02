# Current loans with no payment in the last 60 days

## Problem

Operations wants a list of loans that still look current but have gone quiet. As of the 2024-12-31 snapshot, find current loans that were originated on or before 2024-10-31 (so they have had time to make a payment) and that have no payment dated in the last 60 days of the snapshot.

This is an anti join: loans minus the loans that paid recently.

## Input

- `loans.loan_id`, `loans.customer_id`, `loans.originated_date`, `loans.amount`, `loans.status`
- `payments.loan_id`, `payments.payment_date`
- Snapshot date: 2024-12-31
- Recent payment window: 2024-11-01 through 2024-12-31 inclusive (60 days back from the snapshot, counting 2024-11-01 as day 60)

## Output

- One row per qualifying loan
- Columns, in this order: `loan_id`, `customer_id`, `originated_date`, `amount`, `last_payment_date`, `days_since_last_payment`
- `last_payment_date` is the most recent payment on that loan for any date, or NULL if the loan has no payments at all
- `days_since_last_payment` is the snapshot date minus `last_payment_date`, or NULL when there is no payment
- Sort by `loan_id`

## Constraints

DuckDB SQL in `solution.sql`. Use `NOT EXISTS`, `LEFT JOIN ... IS NULL`, or `EXCEPT`. Do not filter payments in a way that silently drops loans with no payment history.
