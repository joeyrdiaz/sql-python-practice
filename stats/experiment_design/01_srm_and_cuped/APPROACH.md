# Approach

## Reasoning

Sample ratio mismatch is a test of the assignment, so the counts come from `assignments` and the expected share is one half. I used a chi square goodness of fit and the usual 0.001 threshold, which is stricter than a 0.05 product test because you want to notice a broken randomizer. The lift uses customers who have both a pre and a post mean, so CUPED has a covariate. Theta is the pooled least squares coefficient of post on pre. Subtracting `theta * (pre - mean(pre))` removes the part of post spend that was already visible before launch, which should leave the treatment gap close to the raw gap here (the groups were balanced) while reducing variance in a real book.

## Complexity or pitfalls

Running SRM only on customers who remain in the post period can hide assignment bias or invent a mismatch that is really attrition. A 0.05 threshold on SRM is also a common interview miss: with tens of thousands of users you will fail often by chance, which is why many teams use 0.001. CUPED will not save you if the pre period is itself affected by the treatment, or if you compute theta inside each variant rather than pooled. Relative lift should stay attached to the control mean, not the adjusted control mean, so the two relative numbers share a denominator.
