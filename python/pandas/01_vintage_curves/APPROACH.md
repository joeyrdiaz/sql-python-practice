# Approach

## Reasoning

I filtered to 36 month loans in 2022 and 2023, then computed month differences at the monthly grain so day of month would not change seasoning. The denominator is the original pool, not the loans still observable at each month, because every loan in a reported month has had time to reach that month. The 2023 curve therefore stops at month 12, while 2022 can run through month 24. That is the point of the exercise: you can compare 2022 and 2023 only through the month both vintages have fully seasoned.

## Complexity or pitfalls

Using a single cutoff of 24 months for both years would understate 2023 defaults at later months (right censoring) and make the newer book look safer. The other failure mode is a shrinking denominator that drops loans not yet seasoned, which mixes a changing mix of origination months into the rate. Charge off in the origination month would be month on book 0; this book charges off from month 2 onward, but the definition should still use "on or before" the month, not a strict greater than.
