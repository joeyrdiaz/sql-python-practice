-- W02. Time between loans for repeat borrowers
-- Step 1: keep only customers with two or more loans.
-- Step 2: LAG over each customer's loans, ordered by date (loan_id breaks same day ties).
WITH repeat_customers AS (
    SELECT customer_id
    FROM loans
    GROUP BY customer_id
    HAVING COUNT(*) >= 2
),
ordered AS (
    SELECT
        l.customer_id,
        l.loan_id,
        l.originated_date,
        LAG(l.loan_id) OVER w         AS prior_loan_id,
        LAG(l.originated_date) OVER w AS prior_originated_date
    FROM loans AS l
    JOIN repeat_customers AS r USING (customer_id)
    WINDOW w AS (PARTITION BY l.customer_id ORDER BY l.originated_date, l.loan_id)
)
SELECT
    customer_id,
    loan_id,
    originated_date,
    prior_loan_id,
    prior_originated_date,
    DATE_DIFF('day', prior_originated_date, originated_date) AS days_since_prior_loan
FROM ordered
ORDER BY customer_id, originated_date, loan_id;
