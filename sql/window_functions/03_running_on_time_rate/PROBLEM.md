# W03. Running on time payment rate by loan

## Problem

For each payment, show how reliable the borrower has been on that loan so far: the running share of payments made on time. This practices running window frames with explicit `ROWS` bounds and a deterministic order.

## Input

`payments`: `payment_id`, `loan_id`, `payment_date`, `days_past_due`. On time means `days_past_due = 0`. Snapshot 2024-12-31.

## Output

- One row per payment
- Columns, in this order: `loan_id`, `payment_date`, `payment_id`, `days_past_due`, `payments_so_far`, `on_time_so_far`, `running_on_time_rate`
- The frame is all payments for the loan up to and including the current row, ordered by `payment_date`, then `payment_id`
- Rounding: `running_on_time_rate` to 4 decimal places
- Sort by: `loan_id`, `payment_date`, `payment_id`

## Constraints

Use the committed Cedar Lane Lending tables only. Do not hard code the numeric answer. Runs in DuckDB.
