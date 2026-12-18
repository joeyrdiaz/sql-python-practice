-- J02. Applications that never became a loan
-- Step 1: keep applications with a final decision: approved, declined, or withdrawn.
--         Pending applications are left out, because a pending application has no
--         outcome yet and cannot be called "never became a loan".
-- Step 2: anti join to loans with a LEFT JOIN, then keep only rows where the loan
--         side is NULL, meaning no loan was ever booked for that application.
SELECT
    a.application_id,
    a.customer_id,
    a.applied_date,
    a.channel,
    a.decision,
    a.approved_amount
FROM applications AS a
LEFT JOIN loans AS l
  ON l.application_id = a.application_id
WHERE a.decision IN ('approved', 'declined', 'withdrawn')
  AND l.loan_id IS NULL
ORDER BY a.application_id;
