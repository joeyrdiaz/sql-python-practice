# EXPLAIN comparison

DuckDB 1.2.2, in memory, Cedar Lane Lending tables loaded from the committed CSVs. Row estimates come from `EXPLAIN`, actual row counts from `EXPLAIN ANALYZE`. The DuckDB plans are drawn as wide box diagrams, so each plan below is summarized as its operator tree, with the estimates and actual counts copied from the output. Timings on a book this small are a few milliseconds and vary from run to run, so they are not used to rank the versions.

## Row estimates and actual rows

| Step | Correlated subquery (two scalar subqueries) | `QUALIFY` rewrite (shipped) | Ranked CTE rewrite |
|---|---|---|---|
| `loans` scan, 2024 filter | est ~85, actual 101 | est ~85, actual 101 | est ~85, actual 101 |
| `payments` scans | 2 scans, est ~8,794 each, actual 8,696 each | 1 scan, est ~8,794, actual 8,696 | 1 scan, est ~8,794, actual 8,794 |
| Rows entering the window or aggregate | 533 in each of 2 branches | 542 (533 payments plus 9 loans with no payments) | 8,794 (every payment in the book) |
| Rows kept as latest per loan | 92 in each branch | 101 after `QUALIFY` | 416 after `rn = 1`, one per loan with a payment |
| Final rows | 101 | 101 | 101 |

The `loans` estimate of ~85 is low against the actual 101, but it is the same in every plan, so it does not change the comparison.

## Correlated subquery version

Query: the correlated version in [APPROACH.md](APPROACH.md).

```text
PROJECTION                         ~1080 Rows   actual 101
  ORDER_BY l.loan_id ASC                        actual 101
    LEFT_DELIM_JOIN  SINGLE        ~1080 Rows   actual 101     (amount subquery)
      LEFT_DELIM_JOIN  SINGLE       ~173 Rows   actual 101     (date subquery)
        SEQ_SCAN loans, 2024 filter  ~85 Rows   actual 101
        HASH_JOIN SINGLE                        actual 101
          FILTER (limit_rownum <= 1)            actual 92
            WINDOW ROW_NUMBER() OVER (PARTITION BY loan_id ORDER BY payment_date DESC, payment_id DESC)
                                                actual 533
              HASH_JOIN INNER                   actual 533
                SEQ_SCAN payments  ~8794 Rows   actual 8696
                DELIM_SCAN
      HASH_GROUP_BY                             actual 101
      HASH_JOIN SINGLE                          actual 101
        FILTER (limit_rownum <= 1)              actual 92
          WINDOW ROW_NUMBER() OVER (PARTITION BY loan_id ORDER BY payment_date DESC, payment_id DESC)
                                                actual 533
            HASH_JOIN INNER                     actual 533
              SEQ_SCAN payments    ~8794 Rows   actual 8696
              DELIM_SCAN
      HASH_GROUP_BY                             actual 101
```

What DuckDB does: it does not run the subquery once per loan. It decorrelates each scalar subquery into a `LEFT_DELIM_JOIN` of type `SINGLE`, which computes the subquery for all outer rows at once. Inside each branch, `ORDER BY ... LIMIT 1` per loan becomes a `ROW_NUMBER` window followed by `limit_rownum <= 1`. Each branch joins `payments` to the distinct 2024 loan ids, which gives the 533 payment rows on 2024 loans, ranks them, and keeps 92, one per 2024 loan that has a payment. The left delim join then attaches that back to all 101 loans, leaving NULL for the 9 with no payments.

The cost that remains is duplication. There are two scalar subqueries, one for the date and one for the amount, so the plan has two branches, two scans of `payments`, and two window computations over the same 533 rows.

A second correlated version, with `(SELECT MAX(p.payment_date) ...)` for the date and a nested correlated `MAX` to find the amount, is also decorrelated, but it scans `payments` three times: actual 8,696, 8,696 and 8,794 rows.

## QUALIFY rewrite (shipped)

```text
PROJECTION                         ~1758 Rows   actual 101
  ORDER_BY l.loan_id ASC                        actual 101
    FILTER (#6 = 1)                ~1758 Rows   actual 101     (QUALIFY rn = 1)
      WINDOW ROW_NUMBER() OVER (PARTITION BY loan_id ORDER BY payment_date DESC NULLS LAST, payment_id DESC NULLS LAST)
                                                actual 542
        HASH_JOIN RIGHT            ~8794 Rows   actual 542
          SEQ_SCAN payments        ~8794 Rows   actual 8696
          SEQ_SCAN loans, 2024 filter ~85 Rows  actual 101
```

One scan of `payments`, one join, one window over 542 rows, one filter down to 101. DuckDB turned the written `LEFT JOIN` from loans into a `RIGHT JOIN` from payments, which keeps the same rows. The window estimate of ~8,794 is far above the actual 542, because the optimizer does not carry the 2024 filter on loans through the join into its estimate. The actual count is the one to reason with: 533 payments on 2024 loans plus 9 NULL rows for loans with no payments.

## Ranked CTE rewrite

```text
PROJECTION                         ~1758 Rows   actual 101
  ORDER_BY l.loan_id ASC                        actual 101
    HASH_JOIN RIGHT                ~1758 Rows   actual 101
      FILTER (rn = 1)              ~1758 Rows   actual 416
        WINDOW ROW_NUMBER() OVER (PARTITION BY loan_id ORDER BY payment_date DESC NULLS LAST, payment_id DESC NULLS LAST)
                                   ~8794 Rows   actual 8794
          SEQ_SCAN payments        ~8794 Rows   actual 8794
      SEQ_SCAN loans, 2024 filter    ~85 Rows   actual 101
```

Also one scan of `payments`, but the window runs over all 8,794 payments, including payments on loans originated from 2020 to 2023, and keeps 416 latest payments, one per loan with a payment in the whole book. The right join then keeps the 101 rows for 2024 loans. The `QUALIFY` version does the same work on 542 rows instead of 8,794, which is why it is the shipped one.

## Why the rewrite still matters

In DuckDB the correlated subquery is not slow in the textbook sense, because the optimizer rewrites it into a set based plan. That is not guaranteed everywhere. An engine that does not decorrelate a scalar subquery, or a correlated form it cannot flatten, can fall back to running the lookup once per outer row, which grows with the number of loans times the payments per loan. Writing the window version makes the single pass explicit, so the plan does not depend on how clever the optimizer is on PostgreSQL, SQL Server, Snowflake or DuckDB.

The rewrite is also easier to read and to extend. One join and one window replace two repeated lookups, and adding another column from the latest payment, such as `days_past_due`, is one more column in the SELECT instead of a third correlated subquery and a third pass.
