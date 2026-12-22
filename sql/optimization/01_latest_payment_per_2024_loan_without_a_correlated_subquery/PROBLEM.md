# O01. Latest payment per 2024 loan, without a correlated subquery

## Problem

Portfolio monitoring wants the most recent payment on every loan originated in 2024: when it was paid and how much. Loans with no payments yet must still appear, with NULL payment fields. The natural first draft uses a correlated subquery in the SELECT list, one lookup per loan. Write that correlated version in the approach note, then ship a rewrite with a window function or `QUALIFY` that returns the same rows. Compare the DuckDB `EXPLAIN` row estimates of the two versions and explain why the rewrite is cheaper or safer. This practices replacing a slow correlated pattern with a set based window rewrite, and reading a query plan.

## Input

`loans`: `loan_id`, `customer_id`, `originated_date`. `payments`: `payment_id`, `loan_id`, `payment_date`, `amount`. Snapshot 2024-12-31.

## Output

- One row per loan originated in 2024
- Columns, in this order: `loan_id`, `customer_id`, `originated_date`, `last_payment_date`, `last_payment_amount`
- A 2024 loan with no payments stays in the result with NULL `last_payment_date` and `last_payment_amount`
- If a loan has two payments on the same date, the one with the higher `payment_id` is the latest
- Amounts are the payment amounts from `payments`, in dollars with 2 decimal places
- Sort by: `loan_id`
- The correlated subquery version and the `EXPLAIN` comparison go in the approach note and in `EXPLAIN.md`, not in the result

## Constraints

Use the committed Cedar Lane Lending tables only. Do not hard code the numeric answer. The shipped `solution.sql` uses a window function or `QUALIFY` and no correlated subquery. Runs in DuckDB.
