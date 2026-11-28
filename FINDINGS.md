# A narrower set did not come from the cost-aware objective

The proposed one-step exact-width gain per observation cost lost to the strongest of six frozen controls. Mean final loss was **0.906494**, compared with **0.822754** for the cost-blind reconstruction of the paper’s surrogate. The proposal’s gain was **−0.083740**, or **−8.374 percentage points** on the 0–1 loss scale. Its paired 95% bootstrap interval was **[−0.091553, −0.076172]**.

The frozen target required a gain of at least 0.05, a positive lower interval endpoint, and the per-regime coverage gate. The target was missed. No policy, objective, tie rule, sample size or trajectory was changed after seeing these outcomes.

## What was actually run

This is an independently authored transfer of the shared-wealth confidence recurrence in Cho, Lindon and Kallus’s [Agent Evaluation Without Ground Truth](https://arxiv.org/abs/2611.31539v1). It uses 1,024 authored finite simulations: eight regimes, 128 paired trajectories in each, four hidden Bernoulli decisions and a 256-unit observation budget. Each policy receives the same hidden setup and fresh global-epoch draws. Four observations form a purchased block; draw prices are 1, 2, 4 and 8.

The experiment tests acquisition under unequal costs. Optional stopping, shared wealth and post-trajectory nonnegative target weights already belong to the paper. The surrogate controls rebuild its convex surrogate with one-step exact conditional integration and a 33-point transfer grid. They do not reproduce the original multi-step rollout linear program, paid-agent trajectories, NetworkX timing experiment or Figure 1.

## All methods, without dropping empty or failed cases

| Acquisition policy | Mean final loss | Exact quality-set misses / 1,024 | Empty sets | Purchased blocks | Zero-transfer blocks |
|---|---:|---:|---:|---:|---:|
| Exact gain / cost, proposal | 0.906494 | 2 | 0 | 51,012 | 49,976 |
| Exact gain, cost blind | 0.906494 | 2 | 0 | 51,012 | 49,976 |
| Surrogate / cost | 0.830566 | 3 | 0 | 37,149 | 26,925 |
| Surrogate, cost blind | 0.822754 | 2 | 0 | 29,351 | 18,843 |
| Cyclic acquisition with surrogate transfers | 0.883545 | 0 | 0 | 19,456 | 10,621 |
| Least cumulative spend with surrogate transfers | 0.884033 | 0 | 0 | 30,720 | 21,016 |
| Predictive entropy / cost with surrogate transfers | 0.907471 | 1 | 0 | 63,052 | 52,375 |

Loss is the hull width of the exact retained quality set; an empty set receives loss 1 rather than an artificially attractive width 0. Empty sets did not occur in these runs. The retained set can have holes, so exact-set coverage and hull coverage remain separate quantities in the saved results.

The exact gain/cost policy made zero transfers in 97.97% of its purchased blocks. Some zero-transfer blocks still update accumulated excess wealth; zero transfer and no stake are distinct. The proposal had 31,597 no-stake blocks. These are descriptive counts, not an ablation proving that a particular tie rule caused its disadvantage. The cost-blind exact objective tied its aggregate mean; that equality alone does not establish that every trajectory or purchase was identical.

The plotted paths invert current wealth. They do not intersect all earlier confidence sets, so an excluded world can later re-enter and width can increase. Equal-cost curves preserve that observed behavior; they are not made monotone for presentation.

## Coverage and uncertainty

The proposal missed the exact true quality in two of 1,024 trajectories: one in `half-expensive-independent` and one in `full-expensive-shared`. The worst per-regime one-sided 95% exact binomial upper bound was 0.036524. All eight upper bounds were below the prespecified 0.125 gate, so this finite simulation gate passed.

That is not a new coverage theorem. Conditional e-value restrictions, predictable bets/acquisition and the declared decision universe remain assumptions of the original method. The simulation supplies fresh conditional observations by construction. It does not test arbitrary evaluator bias, serial reuse of noise, missing real-agent outcomes or deployment safety.

The interval uses 2,000 paired within-regime trajectory bootstrap draws. Each draw reselects the minimum mean loss among all six controls. Regimes are the eight authored conditions, not independent samples from a population of real tasks. The smaller amended sample size changes Monte Carlo precision and the power of the coverage gate.

## Numerical and execution evidence

The scientific input commit is `6285fdbefb9a32fd3dd2202158384d29c8cc54ae`; the committed manifest is `be4dd2936c75d77e84ac0a58695d2e7854c03bc9`. All 31 frozen scientific paths were verified before launch and again by the independent checker. The source run took 617.892 seconds on the shared local machine. Selector times in the result file are observed wall-clock intervals and are not portable performance rankings.

The independent audit passed all 7,168 policy-trajectory receipts, including oracle observations, acquisition choices, exact rational confidence sets, all reported aggregates and all 2,000 bootstrap draws. It independently resolved 3,968 rational candidate cases. The scientific result SHA256 is `70eb4895202b62a655f336cf47d311090ab357ce587825f0b079bc3304252d41`.

The website uses only the first two IDs selected prospectively in each regime: 16 trajectories × seven policies. A separate shipping checker confirmed all 112 exported replays and independently reconstructed all 4,234 displayed events. The separate reader-authored application uses exact BigInt rational arithmetic; its inputs are supplied by the reader and do not extend the measured sample.

## What remains open

The one-step cost-aware exact objective was not an improvement in this suite. A longer-horizon acquisition objective or an explicitly justified alternative treatment of zero immediate gain could be tested next, with new controls and a new prospective protocol. Neither is implemented or claimed here. The current artifact is a reproducible negative result and a way to inspect the mechanism, not a favorable result chosen after a search.
