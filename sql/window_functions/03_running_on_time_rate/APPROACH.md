# Approach

## Reasoning

The grain is one row per payment, so no grouping, only window functions. I defined one named window: partition by loan, order by `payment_date` then `payment_id`, frame `ROWS BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW`. Over that window, `COUNT(*)` is the payments so far and `SUM(CASE WHEN days_past_due = 0 THEN 1 ELSE 0 END)` is the on time payments so far. The rate is one divided by the other, rounded to 4 places.

Checks: 8,794 rows, one per payment. On each loan's last row, `payments_so_far` adds up to 8,794 and `on_time_so_far` adds up to 7,935, which matches a plain count of on time payments in the table.

## Complexity or pitfalls

Write the frame explicitly. With `ORDER BY` and no frame, the default is `RANGE BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW`, which treats rows with the same order value as one peer group. If two payments on a loan ever shared a date and you ordered by date alone, both rows would show the total through both payments. `ROWS` plus the `payment_id` tiebreaker makes each row see exactly the payments before it.

Integer division is the other trap. In many databases, including SQL Server and Postgres, an integer divided by an integer truncates, so 3 / 4 gives 0. DuckDB's `/` returns a decimal, but multiplying by `1.0` makes the intent clear in any dialect.

A likely follow up is a trailing version, for example the on time rate over the last 6 payments, which only changes the frame to `ROWS BETWEEN 5 PRECEDING AND CURRENT ROW`.
