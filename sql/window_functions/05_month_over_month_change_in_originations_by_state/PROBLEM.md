# W05. Month over month change in originations by state

## Problem

For each customer state and calendar month in 2023 and 2024, count the loans originated and compute the change from the previous calendar month in the same state. A state and month with no originations still counts as zero. Start reporting in February 2023. This practices building a complete calendar spine before using `LAG`, so the previous row is always the previous month.

## Input

`loans`: `loan_id`, `customer_id`, `originated_date`. `customers`: `customer_id`, `state`. Include every distinct state in `customers`. Snapshot 2024-12-31.

## Output

- One row per state and calendar month, from February 2023 through December 2024
- Columns, in this order: `state`, `origination_month`, `originations`, `prior_month_originations`, `mom_change`
- `origination_month` is a DATE, the first day of the month
- `originations` counts loans, so a customer with two loans in one month contributes two
- `prior_month_originations` is the count for the previous calendar month in the same state. February 2023 uses January 2023
- `mom_change` is `originations` minus `prior_month_originations`, as a difference in loan counts
- A state and month with no originations has 0 originations
- Rounding: none, all counts and changes are integers
- Sort by: `state`, then `origination_month`

## Constraints

Use the committed Cedar Lane Lending tables only. Do not hard code the numeric answer. Runs in DuckDB. Use `LAG` on a complete state and month spine.
