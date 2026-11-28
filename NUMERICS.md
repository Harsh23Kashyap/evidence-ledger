# Numerical decision contract before scoring

The complete authored fixture exposed a binary64 tie issue before any declared study ID was generated. For the entropy control at fixture epoch 11, two valid summation paths placed the gap between transfer 9 and the maximum on opposite sides of the exact 1e-12 tie boundary. The intended policy uses that mathematical cutoff; the audit tolerance is not widened to accept an arbitrary action.

## Exact observed state

The producer caches Fraction common wealth, the two excess balances and minimum offsets. Every update uses the exact block products (1/5)^k(9/5)^(4-k) and the exact transfer fraction j/32. Only purchased past observations enter this cache. Float64 representations are derived from this exact state, so an accumulated floating-point state error cannot enter the selection guard.

The independent checker uses a separate original-equation implementation: it updates A and Abar directly, reconstructs common wealth as 1+sum min(A,Abar), and enumerates candidate label vectors. It imports no producer acquisition, precision, oracle, selection or recurrence function.

## Directed enclosures

An exact Fraction input is converted to the nearest binary64 number. Its exact binary Fraction determines whether the preceding or following float is needed to enclose the true value. Exactly representable inputs remain point intervals.

For every elementary addition, subtraction, multiplication and reciprocal, the lower endpoint is rounded outward with `nextafter(...,-inf)` and the upper endpoint with `nextafter(...,+inf)`. Products consider all four endpoint products. Sums run one term at a time; a final `nextafter` around a library reduction is not treated as a bound for all intermediate rounding. Monotone minimum/maximum operations preserve enclosure. Known nonnegativity tightens excess-balance lower bounds to zero without changing the true mathematical state.

These constructions assume the frozen runtime's ordinary IEEE binary64 arithmetic for the elementary NumPy operations. No unproved fixed epsilon or guessed ulp count substitutes for propagation. A denominator interval containing zero requires exact arithmetic. The strict wealth test retains a vector only if its entire wealth interval is below10, and rejects it only if its entire interval is at least10. Any unresolved vector sends the candidate calculation to Fraction arithmetic.

## Global tie certification

Let [l_i,u_i] enclose every candidate score, L=max l_i and U=max u_i. A candidate is certainly outside the tie set if u_i<L-1e-12. It is certainly inside if l_i>=U-1e-12. The cutoff itself is enclosed from the exact Fraction 1/10^12, with outward subtraction. Inspect candidates in arm/grid order: skip only certified outsiders and select the first certified insider. If an earlier candidate is unresolved, compute exact objectives for all candidates.

This rule covers uncertainty about which candidate is maximal as well as uncertainty about a difference at the tie boundary. A flat zero objective remains certifiable: the first candidate is within the cutoff and its transfer remains zero. The procedure adds no exploration or rescue heuristic.

The exact producer fallback computes the beta-binomial expectation with Fraction probabilities and the normalized second expression of paper Equation112. The independent fallback computes the original A/Abar maximum-of-three expression. Both enumerate the full exact tie set, apply the same rational cutoff, and select its first arm/grid pair. The source stores its tie-set cardinality and canonical hash; the checker rebuilds every member and checks both.

Entropy arm selection also retains the exact tie cutoff. Positive rational predictive probabilities are enclosed with directed Decimal division. Monotonic logarithms are enclosed using correctly rounded Decimal `ln` and its next representable neighbours. Entropy endpoints and the tie comparison then use Fraction arithmetic. Precision80,160,320 is tried in order; an unresolved result becomes a failed receipt, not a substituted arm.

## Cost and reporting

Record one bounded candidate/count pass and an additional exact pass when invoked. Report precision-action counts, exact candidate/count checks, Decimal logarithm evaluations and rational numerator/denominator bit growth in authored timing fixtures. Confidence-set exact fallbacks are recorded separately. The exact state is updated once per purchased block.

`elapsed_ns` measures the selector call, including its precision work. The overall study wall time also includes exact state updates, confidence construction, receipt compression, aggregation and bootstrap. Synthetic observation cost remains the protocol's integer resource unit; it is not CPU time, dollars or an observed API charge.

All refinements precede the scientific seal. The complete binding fixture uses the explicitly authored homogeneous probabilities (0.6,0.4,0.6,0.4) and seed 42, outside the study ID inventory. No declared regime result or improvement estimate informed this correction.
