# Approach

## Reasoning

Start from current loans originated on or before 2024-10-31, then keep those with no payment in the inclusive window from 2024-11-01 to 2024-12-31. I used `NOT EXISTS` for that anti join because the predicate is a date range, which is easy to get wrong in a grouped join. Last payment date is a separate aggregate over all payments, left joined so a loan with no history still appears.

## Complexity or pitfalls

A common mistake is to inner join payments first and then filter the window, which drops loans that never paid and also turns "no recent payment" into "has an old payment that survived the filter." Another is to use 60 days of date math off a timestamp and lose the inclusive start day. In a real book you would also confirm that "current" is a snapshot status, not a slowly changing label, and you would exclude loans that are in deferment or not yet at first payment due.
