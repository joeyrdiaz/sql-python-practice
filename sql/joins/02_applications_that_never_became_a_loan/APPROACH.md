# Approach

## Reasoning

An anti join keeps the rows on the left that have no match on the right. Here the left side is applications and the right side is loans, matched on `application_id`. I started from `applications`, kept only the final decisions with `decision IN ('approved', 'declined', 'withdrawn')`, and used `LEFT JOIN loans` on `application_id`. A left join keeps every application and fills the loan columns with NULL when there is no loan, so `WHERE l.loan_id IS NULL` keeps exactly the applications that never became a loan. Finally I selected the six requested columns and sorted by `application_id`.

Pending: the committed data has 0 pending applications, so none were removed. The filter still lists the three final decisions by name instead of writing `decision <> 'pending'`, so a pending application added later would be left out. A pending application has no decision yet, so it has not had the chance to become a loan, and calling it "never became a loan" would be wrong.

Checks: the result has 327 rows. By decision that is 205 declined, 65 approved and 57 withdrawn. Those add up to the 327 applications with no loan: 752 applications in total, 425 of which have a loan. Every declined and withdrawn application has no loan, as expected, and no loan points at an application that is missing from `applications`. The same 327 application ids come back from an independent version written with `NOT EXISTS`, and `NOT IN` also returns 327 here because `loans.application_id` has no NULLs.

Hand check, application 50025: customer 1013, applied 2024-01-04 through the partner channel, approved on 2024-01-08 for 6,716. `loans` has no row with `application_id` 50025, and the result includes 50025 as approved.

Take up gap: 65 of the 490 approved applications have no loan, which is 65 / 490 = 13.3%. So about 1 in 8 approved applicants never took the loan. For a credit team this is approved business that was underwritten and priced but never booked, so it is the gap between approvals and originations.

## Complexity or pitfalls

`NOT IN` is the trap. If the subquery returns even one NULL, `NOT IN` returns no rows at all. The reason is that `x NOT IN (1, 2, NULL)` is evaluated as `x <> 1 AND x <> 2 AND x <> NULL`, and any comparison with NULL is unknown, so the whole condition is never true. I tested this by adding one NULL `application_id` to the loans list: `NOT IN` dropped from 327 rows to 0, while `NOT EXISTS` and `LEFT JOIN ... IS NULL` both still returned 327. `loans.application_id` has no NULLs today, but a column that is clean now can pick up NULLs later, so `NOT EXISTS` is the safer habit. `NOT EXISTS` is safe because it only asks whether a matching row exists, and a NULL never matches. `LEFT JOIN ... IS NULL` is safe for the same reason, as long as the NULL test is on a column that is never NULL on the loans side, such as `loan_id`.

Where the filter goes matters with a left join. The condition `l.loan_id IS NULL` has to stay in `WHERE`, because it is the anti join test. A condition on the loans table such as `l.status = 'current'` would belong in `ON`, since putting it in `WHERE` would drop the unmatched rows and turn the left join into an inner join.

Excluding pending is a business definition, not just a filter. If pending applications were counted as "never became a loan", the take up gap would be overstated, because some of them will be approved and book a loan later.

Recency is a second definition question. Origination can lag the decision by up to 21 days in this book. One approved application with no loan, 50085, was decided 16 days before the 2024-12-31 snapshot, so it may still originate. Leaving it in, the gap is 65 / 490 = 13.3%. Counting only approvals older than 21 days, it is 64 / 486 = 13.2%. The problem asks for applications with no loan as of the snapshot, so the result keeps 50085, but a production take up report should give recent approvals time to fund before calling them not taken up.

A likely follow up is to use `NOT EXISTS` instead, which reads as "keep this application when no loan exists for it":

```sql
SELECT a.application_id, a.customer_id, a.applied_date, a.channel, a.decision, a.approved_amount
FROM applications AS a
WHERE a.decision IN ('approved', 'declined', 'withdrawn')
  AND NOT EXISTS (
      SELECT 1
      FROM loans AS l
      WHERE l.application_id = a.application_id
  )
ORDER BY a.application_id;
```

It returns the same 327 rows.
