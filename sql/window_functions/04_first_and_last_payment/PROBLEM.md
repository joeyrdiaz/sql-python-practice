# W04. First and last payment on each 2023 loan

## Problem

For every loan originated in 2023, show its first payment and its most recent payment side by side: the date and the amount of each. Loans with no payments at all must still appear, with NULL payment fields. This practices `FIRST_VALUE` and `LAST_VALUE`, and the window frame that `LAST_VALUE` needs to return the true last row.

## Input

`loans`: `loan_id`, `originated_date`. `payments`: `payment_id`, `loan_id`, `payment_date`, `amount`. Snapshot 2024-12-31.

## Output

- One row per loan originated in 2023
- Columns, in this order: `loan_id`, `first_payment_date`, `first_payment_amount`, `last_payment_date`, `last_payment_amount`
- The frame for `LAST_VALUE` is the whole loan: `ROWS BETWEEN UNBOUNDED PRECEDING AND UNBOUNDED FOLLOWING`
- A 2023 loan with no payments stays in the result with NULL first and last fields
- Amounts are the payment amounts from `payments`, in dollars with 2 decimal places
- Sort by: `loan_id` (payments on a loan are ordered by `payment_date`, then `payment_id` if two share a date)

## Constraints

Use the committed Cedar Lane Lending tables only. Do not hard code the numeric answer. Runs in DuckDB.
