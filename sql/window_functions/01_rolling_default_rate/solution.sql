WITH calendar AS (
    SELECT CAST(d AS DATE) AS origination_month
    FROM generate_series(DATE '2023-01-01', DATE '2024-12-01', INTERVAL 1 MONTH) AS t(d)
),
grades AS (
    SELECT DISTINCT grade FROM loans
),
spine AS (
    SELECT g.grade, c.origination_month
    FROM grades AS g
    CROSS JOIN calendar AS c
),
agg AS (
    SELECT
        grade,
        CAST(date_trunc('month', originated_date) AS DATE) AS origination_month,
        COUNT(*) AS originations,
        SUM(default_flag) AS defaults
    FROM loans
    WHERE originated_date >= DATE '2023-01-01'
      AND originated_date < DATE '2025-01-01'
    GROUP BY 1, 2
),
filled AS (
    SELECT
        s.grade,
        s.origination_month,
        COALESCE(a.originations, 0) AS originations,
        COALESCE(a.defaults, 0) AS defaults
    FROM spine AS s
    LEFT JOIN agg AS a
      ON a.grade = s.grade
     AND a.origination_month = s.origination_month
)
SELECT
    grade,
    origination_month,
    originations,
    defaults,
    ROUND(
        CASE WHEN originations = 0 THEN NULL
             ELSE defaults * 1.0 / originations
        END,
        4
    ) AS default_rate,
    ROUND(
        CASE WHEN SUM(originations) OVER w = 0 THEN NULL
             ELSE SUM(defaults) OVER w * 1.0 / SUM(originations) OVER w
        END,
        4
    ) AS trailing_3m_default_rate
FROM filled
WINDOW w AS (
    PARTITION BY grade
    ORDER BY origination_month
    ROWS BETWEEN 2 PRECEDING AND CURRENT ROW
)
QUALIFY origination_month >= DATE '2023-03-01'
ORDER BY grade, origination_month
