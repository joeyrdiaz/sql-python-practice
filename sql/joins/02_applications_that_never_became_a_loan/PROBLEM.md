# J02. Applications that never became a loan

## Problem

Credit wants the list of applications that went through a decision but never turned into a loan. Return applications whose decision is approved, declined, or withdrawn, and that have no row in `loans`. Include pending applications only if you can justify it in the approach note, because pending is not a "never became a loan" fact yet. Then compute the share of approved applications with no loan. That take up gap belongs in the approach note. This practices the anti join: keeping rows from one table that have no match in another.

## Input

`applications`: `application_id`, `customer_id`, `applied_date`, `channel`, `requested_amount`, `decision`, `decision_date`, `approved_amount`. `loans`: `loan_id`, `application_id`, `customer_id`, `originated_date`. Snapshot 2024-12-31.

## Output

- One row per qualifying application
- Columns, in this order: `application_id`, `customer_id`, `applied_date`, `channel`, `decision`, `approved_amount`
- Keep only `decision` in (`approved`, `declined`, `withdrawn`)
- `approved_amount` is NULL for declined and withdrawn applications
- Sort by: `application_id`
- The approved take up gap, approved applications with no loan divided by all approved applications, goes in the approach note, not in the result

## Constraints

Use the committed Cedar Lane Lending tables only. Do not hard code the numeric answer. Use `NOT EXISTS`, `LEFT JOIN ... IS NULL`, or `EXCEPT`. Runs in DuckDB.
