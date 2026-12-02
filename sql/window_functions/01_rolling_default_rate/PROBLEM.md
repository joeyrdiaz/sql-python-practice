# Trailing three month default rate by grade

## Problem

Credit risk reviews rarely look at a single origination month in isolation. A thin month can make a grade look suddenly safer or riskier. Build a monthly origination vintage table by grade for 2023 and 2024, then add a trailing three calendar month default rate that is weighted by the number of loans, not by a simple average of monthly rates.

## Input

- `loans.originated_date`, `loans.grade`, `loans.default_flag`
- Include originations from 2023-01-01 through 2024-12-31
- Snapshot date is 2024-12-31 (defaults are those already charged off in the book)

## Output

- One row per grade and calendar month, starting in 2023-03-01 (the first month with a full three month window) through 2024-12-01
- Include grade and month combinations with zero originations, so the calendar window is complete
- Columns, in this order: `grade`, `origination_month`, `originations`, `defaults`, `default_rate`, `trailing_3m_default_rate`
- `origination_month` is the first day of the month
- `default_rate` is defaults divided by originations in that month, or NULL when originations is 0
- `trailing_3m_default_rate` is the sum of defaults over this month and the prior two calendar months, divided by the sum of originations over the same window, or NULL when that window has zero originations
- Round both rates to 4 decimal places
- Sort by `grade`, then `origination_month`

## Constraints

DuckDB SQL in `solution.sql`. Do not hard code rates. Use a window frame on a complete grade and month spine, not a frame of the last three months that happened to have originations.
