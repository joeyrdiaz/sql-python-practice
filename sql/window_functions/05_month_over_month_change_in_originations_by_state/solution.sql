-- W05. Month over month change in originations by state
-- Step 1: build every state and calendar month from January 2023 to December 2024.
-- Step 2: count originations by customer state and month, then fill missing months with zero.
-- Step 3: LAG within each state, and only then drop January 2023 from the report.
WITH calendar AS (
    SELECT CAST(d AS DATE) AS origination_month
    FROM generate_series(DATE '2023-01-01', DATE '2024-12-01', INTERVAL 1 MONTH) AS t(d)
),
states AS (
    SELECT DISTINCT state
    FROM customers
    WHERE state IS NOT NULL
),
spine AS (
    SELECT s.state, c.origination_month
    FROM states AS s
    CROSS JOIN calendar AS c
),
monthly AS (
    SELECT
        c.state,
        CAST(date_trunc('month', l.originated_date) AS DATE) AS origination_month,
        COUNT(*) AS originations
    FROM loans AS l
    JOIN customers AS c
      ON c.customer_id = l.customer_id
    WHERE l.originated_date >= DATE '2023-01-01'
      AND l.originated_date <  DATE '2025-01-01'
    GROUP BY 1, 2
),
filled AS (
    SELECT
        s.state,
        s.origination_month,
        COALESCE(m.originations, 0) AS originations
    FROM spine AS s
    LEFT JOIN monthly AS m
      ON m.state = s.state
     AND m.origination_month = s.origination_month
),
with_prior AS (
    SELECT
        state,
        origination_month,
        originations,
        LAG(originations) OVER (
            PARTITION BY state
            ORDER BY origination_month
        ) AS prior_month_originations
    FROM filled
)
SELECT
    state,
    origination_month,
    originations,
    prior_month_originations,
    originations - prior_month_originations AS mom_change
FROM with_prior
WHERE origination_month >= DATE '2023-02-01'
ORDER BY state, origination_month;
