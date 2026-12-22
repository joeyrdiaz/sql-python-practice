# Approach

## Reasoning

The output grain is one row per 2024 loan, and the latest payment is one row chosen from that loan's payments. The first draft does that choice with a correlated subquery in the SELECT list, which is the version this problem asks me to rewrite:

```sql
SELECT
    l.loan_id,
    l.customer_id,
    l.originated_date,
    (SELECT p.payment_date FROM payments AS p WHERE p.loan_id = l.loan_id
      ORDER BY p.payment_date DESC, p.payment_id DESC LIMIT 1) AS last_payment_date,
    (SELECT p.amount FROM payments AS p WHERE p.loan_id = l.loan_id
      ORDER BY p.payment_date DESC, p.payment_id DESC LIMIT 1) AS last_payment_amount
FROM loans AS l
WHERE l.originated_date >= DATE '2024-01-01'
  AND l.originated_date <  DATE '2025-01-01'
ORDER BY l.loan_id;
```

A correlated subquery refers to a column of the outer query, here `l.loan_id`. Read literally, the database takes one 2024 loan, looks up that loan's payments, sorts them newest first, keeps the top one, then moves to the next loan. It is correct, and a scalar subquery returns NULL when it finds nothing, so loans with no payments survive. The cost is that the lookup is written once per loan, and here it is written twice, once for the date and once for the amount.

The shipped rewrite says the same thing as one set operation. Start from 2024 loans and `LEFT JOIN payments` on `loan_id`, so a loan with no payments stays as one row with NULL payment columns. Number each loan's rows with `ROW_NUMBER() OVER (PARTITION BY l.loan_id ORDER BY p.payment_date DESC NULLS LAST, p.payment_id DESC NULLS LAST)`, newest first, with `payment_id` as a tiebreaker. `QUALIFY ... = 1` keeps the first row of each loan: its latest payment, or its single NULL row if it has none. `QUALIFY` filters on a window result the way `HAVING` filters on an aggregate, so no extra subquery is needed to filter `ROW_NUMBER`. DuckDB and Snowflake both support it.

I also wrote a second rewrite that ranks all payments in a CTE and `LEFT JOIN`s the rows with `rn = 1` onto the 2024 loans. It returns the same rows, but it ranks every payment in the book, including payments on loans from 2020 to 2023, while the `QUALIFY` version ranks only the rows that survived the join to 2024 loans. So the `QUALIFY` version is the one shipped.

Checks: the result has 101 rows, equal to the 101 loans originated in 2024. 9 of them have NULL payment fields, matching the 9 loans in the book with no payments, all originated in December 2024. The correlated subquery version, a second correlated version that uses `MAX(payment_date)`, the shipped `QUALIFY` rewrite, and the ranked CTE rewrite all return the same 101 rows in the same order, with NULLs on the same 9 loans. An independent pandas check that sorts payments and keeps the last one per loan also matches on every id, date, amount and NULL.

Hand check, loan 20002, customer 1002, originated 2024-02-04, ten payments: 2024-03-16, 2024-04-26, 2024-05-25, 2024-06-11, 2024-07-01, 2024-08-08, 2024-09-20, 2024-10-21, 2024-11-12 and 2024-12-05, each 609.87. The result shows last payment 2024-12-05 at 609.87.

Hand check, loan 20009, customer 1006, originated 2024-12-31: `payments` has no row with `loan_id` 20009. The result keeps 20009 with NULL `last_payment_date` and NULL `last_payment_amount`.

## Complexity or pitfalls

The plans are in [EXPLAIN.md](EXPLAIN.md). The short version: DuckDB does not run the correlated subquery once per loan. It decorrelates it into two `LEFT_DELIM_JOIN` steps, one per subquery, and each of those scans `payments` and builds a `ROW_NUMBER` per loan. So in DuckDB the correlated version already uses a window internally, but it reads `payments` twice, while the `QUALIFY` rewrite reads it once and runs one window. On this small book both finish in a few milliseconds, so the difference is in the plan shape, not in a timing you would notice.

`QUALIFY` is a Snowflake staple, and Snowflake supports it natively, as do DuckDB, BigQuery and Teradata. PostgreSQL and SQL Server do not, so there the same rewrite wraps the window in a CTE or subquery and filters `WHERE rn = 1` outside it.

Join type decides whether loans with no payments survive. An `INNER JOIN` to payments drops the 9 loans with no payments and returns 92 rows. Putting a payment condition in `WHERE`, for example `WHERE p.amount > 0`, turns the left join back into an inner join.

NULL ordering matters across engines. DuckDB orders NULLs last by default in both directions. Snowflake puts NULLs first on a `DESC` sort by default, so writing `NULLS LAST` explicitly keeps the same query correct on both.

A correlated subquery has a second trap: if it can return more than one row, the query fails at runtime with a scalar subquery error. The `LIMIT 1` above prevents that, but a version that matches on `payment_date = MAX(payment_date)` would fail if a loan ever had two payments on its latest date.

A likely follow up is to skip window functions and aggregate instead: `MAX(payment_date)` and `arg_max(amount, (payment_date, payment_id))` grouped by loan, over the same left join. It returns the same 101 rows here.
