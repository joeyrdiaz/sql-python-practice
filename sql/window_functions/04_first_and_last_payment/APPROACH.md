# Approach

## Reasoning

The output grain is one row per 2023 loan, but the window runs over payments, so there are two grains to reconcile. First I filtered `loans` to originations in 2023 and used a `LEFT JOIN` to `payments`, so a 2023 loan with no payments survives as one row with NULL payment columns. Then I took `FIRST_VALUE` of `payment_date` and `amount`, and `LAST_VALUE` of both, over a named window partitioned by loan, ordered by `payment_date` then `payment_id`, with the frame `ROWS BETWEEN UNBOUNDED PRECEDING AND UNBOUNDED FOLLOWING`. That frame runs from the first payment on the loan to the last, so every row of the loan sees the same first and last values. Finally `ROW_NUMBER() = 1` keeps one row per loan.

Checks: 121 rows, equal to the 121 loans originated in 2023. 0 of them have no payments; the 9 loans in the book with no payments were all originated in December 2024. Every first and last date and amount matches an independent check that picks the earliest and latest payment per loan with ordered subqueries.

Hand check, loan 20301, four payments: 2023-08-18, 2023-09-21, 2023-10-27 and 2023-11-10, each 362.75. The result shows first 2023-08-18 at 362.75 and last 2023-11-10 at 362.75.

## Complexity or pitfalls

The `LAST_VALUE` default frame is the trap. With `ORDER BY` and no frame, the default is `RANGE BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW`, so the frame ends at the current row and `LAST_VALUE` returns the current row's own value. On loan 20301 the default frame gives 2023-08-18, 2023-09-21, 2023-10-27 and 2023-11-10 on the four rows, one per payment, instead of 2023-11-10 everywhere. If you then collapse with `DISTINCT`, those rows stay different and the 2023 result grows from 121 rows to 2,011. If you collapse by keeping the first row, every loan quietly reports its first payment as its last. The full frame, `ROWS BETWEEN UNBOUNDED PRECEDING AND UNBOUNDED FOLLOWING`, fixes it.

`FIRST_VALUE` does not have this problem, because the default frame always starts at the first row of the partition.

The join type decides whether loans with no payments survive. An `INNER JOIN` drops them. Here that costs nothing for 2023, since every 2023 loan has a payment, but it is wrong in general: running the same query on the 2024 cohort gives 101 rows with the `LEFT JOIN` and 92 with an `INNER JOIN`. Putting a condition on the payments table in `WHERE`, for example `WHERE p.amount > 0`, turns a left join back into an inner join, so conditions on payments belong in the `ON` clause.

Ordering by date alone is not deterministic if a loan ever has two payments on the same day. No loan does in this data, but `payment_id` is a tiebreaker so first and last stay stable.

A likely follow up is to avoid window functions entirely and aggregate instead: `MIN(payment_date)`, `MAX(payment_date)`, and `arg_min(amount, payment_date)` or `arg_max(amount, payment_date)` grouped by loan, over the same left join. It returns the same 121 rows here.
