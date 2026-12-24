# Approach

## Reasoning

The output grain is one row per cohort year and horizon month, but the cohort itself is one row per customer. So the first step is to collapse `loans` to customers. I sorted `loans` by `customer_id`, `originated_date`, and `loan_id`, then used `groupby("customer_id").head(1)` to keep each customer's earliest loan. Sorting by `loan_id` as well makes the pick deterministic if a customer ever had two loans on the same date, which does not happen in this book. Then I kept customers whose first loan year is 2022 or 2023. That gives 133 customers: 65 in 2022 and 68 in 2023.

The cohort is defined by the first loan, not by any loan in the year. 165 customers have a loan originated in 2022 or 2023, but 50 of them took their first loan in 2020 or 2021. Filtering loans by year first and then grouping by customer would put those repeat borrowers into the wrong cohort and start their clock at the wrong month.

Next I attached payments to customers. `payments` has `loan_id` but no `customer_id`, so I merged payments to `loans` on `loan_id` to get the customer, then merged to the cohort on `customer_id`. The inner merge keeps only payments made by cohort customers, on any of their loans. The problem says "the share of the cohort with at least one payment", and a customer is the unit, so a payment on a later loan still counts as the customer paying.

Then I computed `month_after_origination` as the calendar month difference: `(payment year minus origination year) times 12 plus payment month minus origination month`. A loan originated on 2022-01-24 has month 0 in January 2022, month 1 in February 2022, and month 12 in January 2023. Day of month never enters the calculation.

For each cohort year and horizon, `n_with_payment` is the number of distinct customers with a payment in that month, from `groupby(["first_loan_year", "month_after_origination"])["customer_id"].nunique()`. `n_customers` comes from the cohort table, not from the payments, so customers who paid nothing in a month still sit in the denominator. Finally I divided, rounded to 4 decimal places, and sorted.

Completeness: for each cohort customer I computed the months from their first loan month to December 2024, then took the minimum within each cohort year. The latest first loan month is December 2022 for the 2022 cohort and December 2023 for the 2023 cohort, so the minimums are 24 and 12. Every requested horizon, 0, 1, 3, 6, and 12, is at or below both limits, so all 10 rows are reported. The rule still matters: if month 18 were requested, 2022 would report it and 2023 would not. The cutoff is derived, not typed in, so it would move if the snapshot or the data changed.

Checks: the result has 10 rows. Month 0 is 0 of 65 and 0 of 68, and month 1 is 65 of 65 and 68 of 68. At month 12 the 2022 cohort has 61 of 65 paying (0.9385) and the 2023 cohort has 60 of 68 (0.8824). An independent loop that walks each customer and checks their payment months one at a time gives the same counts.

Hand check, customer 1001: first and only loan 20001, originated 2022-01-24, charged off 2022-11-01. Payments on 2022-02-01, 2022-04-14, and 2022-07-09 fall in month 1 (February 2022), month 3 (April 2022), and month 6 (July 2022). There is no payment in month 0 (January 2022) or month 12 (January 2023). So 1001 counts as retained at months 1, 3, and 6, and not at months 0 or 12.

Hand check, customer 1144: first loan 20155, originated 2022-06-01, charged off 2023-03-01. Later loans 20156 (2022-10-06) and 20157 (2023-02-17). In month 6 (December 2022) the customer has two payments, 20155 on 2022-12-24 and 20156 on 2022-12-11, and counts once. In month 12 (June 2023) the customer has payments on 20156 (2023-06-03) and 20157 (2023-06-09), but none on the first loan, which had charged off. Counting any payment by the customer, 1144 is retained at month 12. Counting only payments on the first loan, 1144 would not be.

Hand check, customer 1186: first loan 20196, originated 2023-11-12, charged off 2024-01-01, and later loan 20197 originated 2024-10-13. Month 1 (December 2023) has a payment on 20196. Months 3 and 6 have none. Month 12 (November 2024) has a payment on 20197 only. Like 1144, 1186 is retained at month 12 on the customer definition and not on the first loan definition.

## Complexity or pitfalls

Month 0 is zero because of how this book is built, not because of a bug. No payment in the book falls in its loan's origination month, and every loan that has payments makes its first payment in the following calendar month. So month 0 retention is 0.0 for both cohorts and month 1 is 1.0. If someone saw 0 at month 0 they might think the join failed; checking the gap from origination to first payment shows it is real.

Counting rows instead of customers inflates the numerator. Across the five horizon months, 67 of the 514 cohort customer months with a payment have more than one payment, because repeat borrowers pay on two loans in the same month. Using `.size()` or `count()` instead of `nunique()` would count those twice. For example, the 2022 cohort at month 12 has 61 distinct paying customers but 86 payment rows.

Calendar months versus elapsed days. Dividing days since origination by 30.44 and truncating gives a different answer: month 0 would show 35 paying customers in 2022 and 41 in 2023, because a payment early in the next month can be fewer than 30 days after a late origination. The problem says calendar month, so the month difference is the right measure.

Which payments count. Two payment rows in the book at the reported horizons have `amount` of 0.00 and `days_past_due` of 90: customer 1275 on 2022-10-13 (month 3) and customer 1079 on 2023-07-05 (month 6). They are missed payments recorded on a scheduled date, not money received. The problem says "at least one payment" without a condition on amount, so the result counts any row in `payments`. If retention meant money received, month 3 for 2022 would be 64 of 65 and month 6 for 2023 would be 64 of 68.

Customer activity versus first loan performance. At month 12, two customers, 1144 and 1186, paid only on a later loan. Counting any payment by the customer gives 61 of 65 and 60 of 68. Counting only payments on the first loan gives 60 of 65 and 59 of 68. The result uses the customer definition because the cohort is customers and the problem asks about the cohort's payments. A credit team measuring first loan performance would use the first loan definition, and the approach note is where that choice should be stated.

Right censoring. Reporting a month that part of the cohort has not reached yet treats customers who could not have paid as customers who did not pay, which makes the newest origination months look worse. The completeness rule avoids that by requiring the whole vintage year, including its latest first loan month, to have reached the horizon.

Starting from payments and grouping would also drop cohort customers with no payments at all from `n_customers`. Here every cohort customer has at least one payment, so it would not change the numbers, but taking the denominator from the cohort table is the safe habit.
