# Approach

## Reasoning

The output grain is one row per state and calendar month. I generated every month from January 2023 to December 2024 and used a `CROSS JOIN` with the distinct states in `customers`. Taking states from `customers` keeps a state where customers live even if it had no originations in the period. I joined `loans` to `customers` and counted loans by state and month before joining to the spine. Aggregating first keeps one row per state and month, and the `LEFT JOIN` with `COALESCE` turns missing counts into zero.

`LAG(originations) OVER (PARTITION BY state ORDER BY origination_month)` then reads the previous row within the same state. Because the spine is complete, that row is the previous calendar month, including across the boundary from December 2023 to January 2024. The outer query removes January 2023 only after the window has run, so February 2023 still has January as its prior month.

Checks: there are 10 states, and the same 10 appear in `customers`, in all loans joined to customers, and in 2023 and 2024 loans. Every one of the 425 loans matches a customer, and no customer has a missing state. The full spine has 10 states times 24 months, or 240 cells, of which 103 have zero originations. The report has 10 times 23, or 230 rows, of which 100 have zero originations. Those rows sum to 211 loans; adding the 11 loans from January 2023 gives all 222 loans originated in 2023 and 2024. An independent pandas calculation matches every row.

Hand check, Arizona: March 2023 had 2 loans (20194 on 2023-03-31 and 20309 on 2023-03-17), April 2023 had none, and May 2023 had 1 (20385 on 2023-05-05). April shows a change of 0 minus 2, or negative 2. May shows a change of 1 minus 0, or positive 1.

Hand check, Texas: January 2023 had 3 loans (20080, 20169, 20239) and February 2023 had 2 (20157, 20395). February 2023 shows 2 originations, 3 prior month originations, and a change of negative 1.

## Complexity or pitfalls

`LAG` returns the previous row, not the previous calendar month. Without the spine, the report has only 130 rows and silently drops all 100 zero months. Of those 130 rows, 47 compare against a month that is not the immediately preceding one, and 3 have no prior row at all. Arizona in May 2023 would compare 1 loan with 2 loans in March 2023 and report a decline of 1, when originations actually rose by 1 from April. Georgia in July 2024 would compare with June 2023, thirteen months earlier.

Filtering before the window removes the history the window needs. If January 2023 is dropped before `LAG`, the result still has 230 rows, but all 10 February 2023 rows have NULL prior counts and NULL changes. Texas would lose its decline from 3 to 2. Using `LAG` with a default of 0 would hide the missing history by inventing a prior count.

`PARTITION BY state` keeps the first month of one state from reading the last month of another. If `customers.customer_id` were not unique, the join would duplicate loans and inflate counts; it is unique here.

The state is the one recorded on the customer, and the data has no history of customers moving between states. Also, `mom_change` is an absolute difference. A percentage change would need a separate definition for months whose prior count is zero, because dividing by zero is undefined.
