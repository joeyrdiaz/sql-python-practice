-- W03. Running on time payment rate by loan
-- One row per payment. The frame is every payment on the same loan up to and
-- including this one, ordered by payment_date with payment_id as the tiebreaker.
SELECT
    loan_id,
    payment_date,
    payment_id,
    days_past_due,
    COUNT(*) OVER w AS payments_so_far,
    SUM(CASE WHEN days_past_due = 0 THEN 1 ELSE 0 END) OVER w AS on_time_so_far,
    ROUND(
        SUM(CASE WHEN days_past_due = 0 THEN 1 ELSE 0 END) OVER w * 1.0
        / COUNT(*) OVER w,
        4
    ) AS running_on_time_rate
FROM payments
WINDOW w AS (
    PARTITION BY loan_id
    ORDER BY payment_date, payment_id
    ROWS BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW
)
ORDER BY loan_id, payment_date, payment_id;
