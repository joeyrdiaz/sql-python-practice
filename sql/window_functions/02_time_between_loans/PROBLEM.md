# W02. Time between loans for repeat borrowers

## Problem

How long do repeat borrowers wait before taking their next loan? For every customer with at least two originated loans, show each loan next to the one before it and the days between them. This practices `LAG`, the window function interviewers usually ask about first, and NULL handling on the first row of a partition.

## Input

`loans`: `customer_id`, `loan_id`, `originated_date`. Snapshot 2024-12-31.

## Output

- One row per loan, for customers with two or more loans only
- Columns, in this order: `customer_id`, `loan_id`, `originated_date`, `prior_loan_id`, `prior_originated_date`, `days_since_prior_loan`
- A customer's first loan stays in the result with NULL prior fields
- Sort by: `customer_id`, then `originated_date` (then `loan_id` if two loans share a date)

## Constraints

Use the committed Cedar Lane Lending tables only. Do not hard code the numeric answer. Runs in DuckDB.
