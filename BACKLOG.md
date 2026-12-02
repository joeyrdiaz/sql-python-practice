# Backlog

Forty problems, statements only. Solve them yourself. The five worked examples in the topic folders show the writeup format: a problem file, an approach note with pitfalls, a solution that actually runs, and an expected output the tests can check.

Copy `_templates/PROBLEM.md` into a new folder next to the examples, using the next number in that topic (`02_...`). After you have a passing query or script, write `APPROACH.md`, save `expected.csv` by running your solution once, and add a test if the problem needs an extra invariant. Commit when the suite is green.

Every problem below can be answered from the Cedar Lane Lending tables in `data/generated/`. The snapshot date is 2024-12-31.

## SQL / window functions

### W02. Time between loans for repeat borrowers

For customers with at least two originated loans, use `LAG` to compute the days from each prior `originated_date` to the next. Return `customer_id`, `loan_id`, `originated_date`, `prior_loan_id`, `prior_originated_date`, and `days_since_prior_loan`. Leave the customer's first loan in the result with NULL prior fields. Sort by `customer_id`, then `originated_date`.

### W03. Running on time payment rate by loan

For each payment, add a running share of on time payments on that loan, where on time means `days_past_due = 0`. Columns: `loan_id`, `payment_date`, `payment_id`, `days_past_due`, `payments_so_far`, `on_time_so_far`, `running_on_time_rate` rounded to 4 decimal places. The frame is all payments for the loan up to and including the current row, ordered by `payment_date`, then `payment_id`.

### W04. First and last payment on each 2023 loan

Using `FIRST_VALUE` and `LAST_VALUE` (or an equivalent window), return one row per loan originated in 2023 with the first and last `payment_date` and `amount`. Include loans with no payments, as NULLs. Be explicit about the frame for `LAST_VALUE`.

### W05. Month over month change in originations by state

Join loans to customers. For each state and month in 2023 and 2024, count originations and compute the change versus the prior calendar month in that state (`LAG`). A state-month with no originations should still appear with a zero count so the lag is a true calendar month change. Start reporting in February 2023. Columns: `state`, `origination_month`, `originations`, `prior_month_originations`, `mom_change`.

### W06. Payment streaks (gaps and islands)

For current loans, label consecutive on time payments (`days_past_due = 0`) as streaks. A streak breaks when a payment is late or missing in the monthly sequence. Return one row per streak with `loan_id`, `streak_start`, `streak_end`, and `streak_length_months`. Keep streaks of length 1. Sort by `loan_id`, then `streak_start`.

### W07. 90th percentile loan amount by grade and quarter

For originations in 2023 and 2024, compute the 90th percentile of `amount` by grade and origination quarter, plus the median and the count. Use a continuous percentile (DuckDB `quantile_cont` or `percentile_cont`). Round money to 2 decimal places. Columns: `grade`, `origination_quarter`, `n_loans`, `p50_amount`, `p90_amount`.

### W08. Rank of each customer within their state

Rank customers by total originated amount (sum of `loans.amount`), dense rank within `state`. Customers with no loans have total amount 0 and still appear. Return `customer_id`, `state`, `segment`, `total_originated_amount`, `state_rank`, and `n_customers_in_state`. Ties share a rank and do not leave gaps.

## SQL / joins

### J02. Applications that never became a loan

Return applications whose decision is approved, declined, or withdrawn, and that have no row in `loans`. Include pending applications only if you can justify it in the approach note (pending is not a "never became a loan" fact yet). Columns: `application_id`, `customer_id`, `applied_date`, `channel`, `decision`, `approved_amount`. Sort by `application_id`. Compute the share of approved applications with no loan; that take-up gap belongs in the approach note.

### J03. Latest application per customer, with first loan

For every customer, find the most recent application (latest `applied_date`, then highest `application_id`) and left join the customer's earliest originated loan. Customers with no application should not appear. Customers with no loan should appear with NULL loan fields. Columns: `customer_id`, `application_id`, `applied_date`, `decision`, `first_loan_id`, `first_originated_date`, `first_loan_amount`.

### J04. Funnel by segment and month

For applications in 2023 and 2024, build a monthly funnel: applications, decided applications (not pending), approvals, originations, and loans with at least one payment. Grain is `segment` and the month of `applied_date`. Rates: decision rate, approval rate among decided, take-up rate among approvals, first payment rate among originations, all rounded to 4 decimal places. Define each denominator in the approach note and keep it consistent.

### J05. Overlapping loans for the same customer

A loan's observed end date is `charge_off_date` if charged off, the origination month plus `term_months` if fully paid, and 2024-12-31 if current. Self join loans to find pairs for the same customer whose intervals overlap, with `loan_id_a < loan_id_b`. Return the two loan IDs, dates, and the overlap start and end. If there are no overlaps, the result is empty and the approach note should say so.

### J06. Experiment assignments with a charged off loan

For `line_increase_2024`, list assigned customers who also have at least one charged off loan as of the snapshot. Columns: `customer_id`, `variant`, `segment`, `n_charged_off_loans`, `earliest_charge_off_date`. Sort by `variant`, then `customer_id`. This is a descriptive join, not a causal claim.

### J07. Payments that do not belong to a loan, and loans with no payments

A data quality pair. Query 1: payments whose `loan_id` is not in `loans` (should be empty). Query 2: loans with no rows in `payments`. Return query 2 as the solution table: `loan_id`, `customer_id`, `originated_date`, `status`, `amount`. The approach note should report the count from query 1 as well.

### J08. Declines followed by a later approval

Find customers who had a declined application and, on a later date, an approved application. Return `customer_id`, `first_decline_date`, `later_approval_date`, `days_between`, `later_application_id`, and whether a loan was originated from that later approval. One row per customer, using the earliest decline and the first approval after that decline.

## SQL / optimization

For each of these, commit `solution.sql` plus `EXPLAIN.md` with the DuckDB plan for the slow pattern and the rewrite. The tests will run the rewrite.

### O01. Latest payment per 2024 loan, without a correlated subquery

Return `loan_id`, `customer_id`, `originated_date`, `last_payment_date`, and `last_payment_amount` for every loan originated in 2024, including loans with no payments. Write the correlated subquery version in the approach note, then ship a window or `QUALIFY` rewrite. Compare `EXPLAIN` row estimates.

### O02. Customers with at least one charge off: `IN` versus `EXISTS` versus a semi join

List distinct `customer_id`, `state`, and `segment` for customers who have at least one charged off loan. Produce three plans. Ship the version you would use in production and explain the plan difference on this small book (plans matter more once the tables are large, so be honest about what you can and cannot see here).

### O03. Pre-aggregate payments before joining

Compute total amount paid and maximum `days_past_due` for each loan originated in 2022, including loans with no payments (zeros and NULLs should be defined). Compare a plan that joins every payment row to loans and then groups, versus a plan that aggregates payments first and then left joins. Ship the latter.

### O04. Trailing default rate with the filter in the right place

Recompute the trailing three month default rate by grade, but only for grade D and E, for months in 2024. Show how filtering grades after a window is computed on all grades wastes work, versus filtering in the spine before the window. The numbers should still match a correct window on the subset, because the window is partitioned by grade.

### O05. A date spine versus per row date generation

Build a loan-month panel for current 36 month loans from origination through the snapshot, one row per loan and calendar month, with the latest `days_past_due` in that month or NULL if none. Compare generating months in a correlated way versus a single calendar spine joined on a month range. Ship the spine version.

### O06. Window instead of a self join to the max date

For each customer, return the loan with the largest `amount` (tie break on latest `originated_date`, then highest `loan_id`). Compare a self join to `MAX(amount)` against a `QUALIFY ROW_NUMBER()` version. Include customers with no loans? No: only customers with at least one loan.

## Python / pandas

### P02. Cohort payment retention

For customers whose first loan originated in 2022 or 2023, define month 0 as the origination month of that first loan. For months 0, 1, 3, 6, and 12, compute the share of the cohort with at least one payment in that calendar month. Only report a month when the whole vintage year has reached it by 2024-12-31. Columns: `first_loan_year`, `month_after_origination`, `n_customers`, `n_with_payment`, `retention_rate`.

### P03. Approval rate pivot by segment and state

Among decided applications (exclude pending), compute approval rates by `segment` and `state`. Return a wide table with states as columns, segments as rows, plus a `ALL` row and an `ALL` column. Rates rounded to 4 decimal places. The approach note should state the denominator (decided applications, not all applications).

### P04. Complete monthly origination index

Count originations by grade and month for 2022 through 2024. Reindex to every grade and month in that range, filling missing counts with 0. Then compute a three month moving sum of originations. Return a long table: `grade`, `origination_month`, `originations`, `originations_3m`.

### P05. Winsorize amounts and show the effect

For 2023 originations, winsorize `amount` at the 1st and 99th percentiles of that year (computed on the whole year, then applied). Report, by grade: `n_loans`, `mean_amount`, `mean_amount_winsorized`, `median_amount`, `max_amount`, `max_amount_winsorized`. Medians should barely move; means and maxima might. Round money to 2 decimal places.

### P06. Take-up among approvals

Merge applications and loans. Among applications approved in 2023 or 2024, compute take-up (a loan exists for that `application_id`) by `channel` and by `segment`. Return `channel`, `segment`, `n_approved`, `n_originated`, `take_up_rate`, plus an `ALL` / `ALL` row. Rates to 4 decimal places.

### P07. Loan-month delinquency panel

Build a monthly panel for loans originated in 2023: one row per loan and calendar month from the month after origination through the earlier of charge off, scheduled term end, or 2024-12-31. Attach the maximum `days_past_due` observed in that month, or 0 if there is a payment with no delinquency, or NULL if there is no payment row. Also add a `status_bucket` of `on_time`, `late_1_29`, `dq_30`, `dq_60`, `dq_90_plus`, or `missing`. Return the panel, and in the approach note quote the share in each bucket at month on book 6.

### P08. Time to first 90 DPD

For loans originated in 2022 and 2023, compute months from origination to the first payment with `days_past_due >= 90`. Loans that never hit 90 DPD by the snapshot are censored. Return one summary table with `vintage_year`, `grade`, `n_loans`, `n_ever_90`, `median_months_to_90` among those that hit 90, and `share_ever_90`. Do not treat censored loans as zeros in the median.

## Experiment design

### E02. Minimum detectable effect for the line increase test

Using the analyzed set from the worked CUPED example (customers with pre and post spend in `line_increase_2024`), estimate the two sample minimum detectable effect on post spend at 80% power and 5% two sided Type I error, with the observed group sizes and the observed pooled standard deviation of post spend. Also report the MDE after substituting the CUPED adjusted residuals' standard deviation. Return one row: `n_control`, `n_treatment`, `sd_post`, `mde_raw`, `sd_cuped`, `mde_cuped`. State the formula in the approach note. Do not peek at a library default without writing the formula down.

### E03. Pre period balance

For `line_increase_2024`, test whether control and treatment look similar before launch on: mean pre spend, share in each `segment`, and share in `TX`. Report each metric's control mean, treatment mean, difference, and a p value (t test for spend, two proportion z test or chi square for the shares). Return one row per metric. This is a balance table, not a license to "adjust until balanced."

### E04. Heterogeneous lift by segment

Using the same pre and post spend definitions as the worked example, report raw and CUPED lifts for `line_increase_2024` inside each `segment`. Compute theta two ways and show both: (a) one theta pooled on the full analyzed set, applied inside each segment, and (b) a theta estimated inside the segment. Columns: `segment`, `n_control`, `n_treatment`, `raw_lift`, `cuped_lift_pooled_theta`, `cuped_lift_segment_theta`. In the approach note, say which one you would ship and why.

### E05. Attrition after assignment

For `line_increase_2024`, compare the share of assigned customers with no post period spend month, by variant and by segment. Return `variant`, `segment`, `n_assigned`, `n_missing_post`, `missing_rate`. If missingness differs by variant, discuss whether the CUPED analyzed set is still unbiased.

### E06. A second metric and the multiple comparison issue

On the same analyzed customers, estimate the treatment effect on mean monthly `logins` in the post period (raw and, if you want, CUPED with pre logins). Report both the spend lift from the worked example and this login lift, each with a p value. In the approach note, explain what happens to false positives if a team quotes "whichever metric is significant," and name one correction you could use (Bonferroni or a pre registered primary metric is enough).

### E07. SRM on the imbalanced reminder test

Repeat the worked SRM check on `fees_reminder_2024`, which was not assigned 50/50. Report assigned counts, the chi square p value against 50/50, and `srm_result` at the 0.001 threshold. Then also test against the 50/50 null after you "clean" the data by dropping customers who have no July or August spend. The approach note should say why the second test is the wrong place to start.

### E08. Why not peek week by week

Using post period monthly spend for `line_increase_2024`, compute a two sample t test p value three times: after April only, after April plus May, and after the full April to June window, on customers observed up to that point. Return `through_month`, `n_control`, `n_treatment`, `lift`, `p_value`. The approach note should explain optional stopping, and that this dataset is a demonstration, not a reason to keep peeking in production.

## Metric definitions

### M02. Approval rate among decided applications

For 2023 and 2024, define approval rate as approved applications divided by decided applications (approved, declined, or withdrawn; exclude pending). Report by month of `applied_date` and by `segment`, plus an `ALL` segment. Columns: `applied_month`, `segment`, `n_decided`, `n_approved`, `approval_rate`. In the approach note, contrast this with approved divided by all applications, and with approved dollars divided by requested dollars.

### M03. Count default rate versus dollar default rate

For 2023 originations, compare the loan count default rate (`default_flag`) with the dollar weighted rate (sum of `amount` on charged off loans divided by sum of `amount`). Report both by grade and `ALL`. If the dollar rate is higher, the larger loans are defaulting more often, or vice versa. Round rates to 4 decimal places.

### M04. Snapshot delinquency stock

As of 2024-12-31, among loans with `status = 'current'`, use the latest payment row (by `payment_date`, then `payment_id`) to put each loan in `on_time`, `late_1_29`, `dq_30`, `dq_60`, `dq_90_plus`, or `no_payment`. Report counts and shares. This is a stock measure, not a vintage rate. Say so in the approach note, and do not call it a default rate.

### M05. Weighted average interest rate by origination month

For each origination month in 2023 and 2024, compute the simple average of `interest_rate` and the amount weighted average. Columns: `origination_month`, `n_loans`, `total_amount`, `simple_avg_rate`, `weighted_avg_rate`, rounded to 4 decimal places. Explain when the two series diverge.

### M06. Repeat borrower rate

Define a repeat borrower as a customer with two or more originated loans by the snapshot. Report the share of customers who are repeat borrowers, the share of loans that are a second or later loan, and the median days from first to second origination among customers with at least two loans. One row of scalars, with each definition written in the approach note.

### M07. Early payment default at 90 days versus lifetime charge off

For loans originated in January through June 2023 (so they have at least 18 months of seasoning by the snapshot), compute: the share that was ever 90 DPD within 3 months of origination, the share that charged off by month 6, and the share that charged off by the snapshot. By grade and `ALL`. The approach note should treat these as different products of the same risk process, not as interchangeable KPIs.
