-- O01. Latest payment per 2024 loan, without a correlated subquery
-- Step 1: take loans originated in 2024 and LEFT JOIN their payments, so a loan
--         with no payments stays in as one row with NULL payment columns.
-- Step 2: number each loan's rows from newest to oldest with ROW_NUMBER, ordered
--         by payment_date DESC, then payment_id DESC as a tiebreaker. NULLS LAST
--         keeps a no payment loan from being treated as the newest row.
-- Step 3: QUALIFY keeps row number 1 for each loan: the latest payment, or the
--         single NULL row for a loan with no payments.
SELECT
    l.loan_id,
    l.customer_id,
    l.originated_date,
    p.payment_date AS last_payment_date,
    p.amount AS last_payment_amount
FROM loans AS l
LEFT JOIN payments AS p USING (loan_id)
WHERE l.originated_date >= DATE '2024-01-01'
  AND l.originated_date <  DATE '2025-01-01'
QUALIFY ROW_NUMBER() OVER (
    PARTITION BY l.loan_id
    ORDER BY p.payment_date DESC NULLS LAST, p.payment_id DESC NULLS LAST
) = 1
ORDER BY l.loan_id;
