# Approach

## Reasoning

The grain is grade and calendar month, not loan. I aggregated originations and defaults first, then crossed every grade with every month from January 2023 to December 2024 so a quiet month still occupies a slot in the trailing window. A `ROWS BETWEEN 2 PRECEDING AND CURRENT ROW` frame is a three month calendar window only after that spine exists. The trailing rate uses the sum of defaults over the sum of originations, which is the loan weighted rate. Averaging the three monthly rates would let a 5 loan month count as much as a 40 loan month.

I drop January and February 2023 with `QUALIFY` so every reported trailing rate has three months of history.

## Complexity or pitfalls

If you apply the window to only months with originations, a grade that skipped a month would treat "the last three active months" as adjacent, which is not a three calendar month rate. Division by zero needs a NULL, not a zero rate, when a month or a window has no originations. Because the snapshot is 2024-12-31, late 2024 vintages have had little time to charge off, so the most recent trailing rates will look too low if someone reads them as a final lifetime rate. That is a seasoning issue, not a query bug.
