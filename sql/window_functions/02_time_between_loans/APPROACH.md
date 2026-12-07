# Approach

## Reasoning

The grain is one row per loan. I filtered to repeat customers first with a `GROUP BY ... HAVING COUNT(*) >= 2`, then took `LAG` of both `loan_id` and `originated_date` over a window partitioned by customer and ordered by origination date. A named `WINDOW` clause keeps the two `LAG` calls on exactly the same ordering. `DATE_DIFF('day', prior, current)` gives the gap, and it is NULL automatically on each customer's first loan because the prior date is NULL.

Result: 262 loans across 109 repeat customers. The median gap is 204 days and the shortest is 11.

## Complexity or pitfalls

The trap is filtering in the wrong place. If you put `WHERE prior_loan_id IS NOT NULL` on the output, you drop every first loan, which the problem says to keep. If you filter repeat customers after the window, single loan customers leak in with NULL rows. Filtering before the window avoids both.

Ordering by date alone is not deterministic when one customer has two loans on the same day, so `loan_id` is a tiebreaker. There are no same day ties in this data, but a production query should not depend on that.

An interviewer follow up is often "now give me the average gap per customer" or "flag customers who came back within 30 days." Both build on this result, either with an aggregate over `days_since_prior_loan` or with a `WHERE` on it in an outer query.
