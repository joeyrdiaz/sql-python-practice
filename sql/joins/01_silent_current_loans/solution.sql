WITH last_pay AS (
    SELECT
        loan_id,
        MAX(payment_date) AS last_payment_date
    FROM payments
    GROUP BY loan_id
),
eligible AS (
    SELECT
        loan_id,
        customer_id,
        originated_date,
        amount
    FROM loans
    WHERE status = 'current'
      AND originated_date <= DATE '2024-10-31'
)
SELECT
    e.loan_id,
    e.customer_id,
    e.originated_date,
    e.amount,
    p.last_payment_date,
    DATE '2024-12-31' - p.last_payment_date AS days_since_last_payment
FROM eligible AS e
LEFT JOIN last_pay AS p
  ON p.loan_id = e.loan_id
WHERE NOT EXISTS (
    SELECT 1
    FROM payments AS pay
    WHERE pay.loan_id = e.loan_id
      AND pay.payment_date BETWEEN DATE '2024-11-01' AND DATE '2024-12-31'
)
ORDER BY e.loan_id
