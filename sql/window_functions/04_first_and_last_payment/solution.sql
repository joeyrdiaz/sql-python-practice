-- W04. First and last payment on each 2023 loan
-- Step 1: take loans originated in 2023 and LEFT JOIN their payments, so a loan
--         with no payments stays in the result with NULLs.
-- Step 2: FIRST_VALUE and LAST_VALUE over a frame that spans the whole loan,
--         ROWS BETWEEN UNBOUNDED PRECEDING AND UNBOUNDED FOLLOWING.
-- Step 3: keep one row per loan with ROW_NUMBER = 1.
WITH loan_payments AS (
    SELECT
        l.loan_id,
        p.payment_id,
        p.payment_date,
        p.amount
    FROM loans AS l
    LEFT JOIN payments AS p USING (loan_id)
    WHERE l.originated_date >= DATE '2023-01-01'
      AND l.originated_date <  DATE '2024-01-01'
),
windowed AS (
    SELECT
        loan_id,
        FIRST_VALUE(payment_date) OVER w AS first_payment_date,
        FIRST_VALUE(amount) OVER w       AS first_payment_amount,
        LAST_VALUE(payment_date) OVER w  AS last_payment_date,
        LAST_VALUE(amount) OVER w        AS last_payment_amount,
        ROW_NUMBER() OVER (
            PARTITION BY loan_id
            ORDER BY payment_date, payment_id
        ) AS rn
    FROM loan_payments
    WINDOW w AS (
        PARTITION BY loan_id
        ORDER BY payment_date, payment_id
        ROWS BETWEEN UNBOUNDED PRECEDING AND UNBOUNDED FOLLOWING
    )
)
SELECT
    loan_id,
    first_payment_date,
    first_payment_amount,
    last_payment_date,
    last_payment_amount
FROM windowed
WHERE rn = 1
ORDER BY loan_id;
