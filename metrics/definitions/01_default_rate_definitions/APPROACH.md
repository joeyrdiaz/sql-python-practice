# Approach

## Reasoning

I took the 2023 originations as a fixed cohort, then joined payment history to compute two delinquency definitions and used the charge off flag for lifetime default. First payment default looks only at the first payment row, so a later 90 day event does not create an FPD. Ever 90 looks at any payment. The `ALL` row is computed from the same loan level flags, not by averaging grade rates, so a large C book is not treated as equal to a small E book.

The three rates will not match, and that is the point. FPD is an early warning definition. Ever 90 is a stock of severe delinquency. Lifetime default in this snapshot is charge off by 2024-12-31, so late 2023 loans have had less time to reach it.

## Complexity or pitfalls

A stored `first_payment_default` flag on the loan table may encode a different business rule (for example, FPD only if the loan also charges off). If you average that flag you will not match a payment based definition, which is a good interview discussion about metric ownership. Another pitfall is taking the ratio of averages across grades, or changing the denominator (outstanding loans, loans with a first payment, loans seasoned 12 months). Any of those is defensible, but only after you write it down. This solution keeps one cohort denominator for all three rates so they can be compared.
