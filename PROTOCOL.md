# Cost-aware evidence acquisition — prospective draft

This is a proposal for review, not a frozen or executed experiment. No policy output, Monte Carlo coverage or performance gain has been measured. Implementation and scoring wait for the coordinating agent's mathematical review.

## Question and reproduction boundary

Under a fixed observation-cost budget, does choosing the next decision and its transfer by expected exact confidence-set width reduction per cost outperform the strongest declared allocation control?

The independent baseline reconstructs the paper's shared-wealth recurrence and confidence-set inversion, plus its 33-point surrogate-transfer procedure in a small authored observation model. It also checks the paper's Example 3 and Storey-domination lemma. It does not reproduce the unpublished NetworkX trajectories, the paid agents, the right-Haar likelihood implementation, the full conditional trajectory simulator or Figure 1. The original paper already proves optional-stopping validity and accommodates data-driven target weights; those are not new contributions here.

## Exact assumptions and recurrence

There are M=4 decisions. Each trajectory has hidden Bernoulli means p_i, drawn before observations, and fixed hidden correctness labels theta_i=1[p_i>1/2]. Only the evaluator sees p_i/theta_i. All policies see costs and past requested observations. With X in {-1,+1}, P(X=+1|p_i)=p_i, define incremental e=1-(4/5)X and ebar=1+(4/5)X. Under theta_i=1, E[e|past,p_i]<=1; under theta_i=0, E[ebar|past,p_i]<=1. Integrating over the hidden law gives the paper's theta-weighted conditional inequalities (Assumption 3 / Equation 4). Future observations are independent conditional on p; there is no serial-noise robustness claim.

At formal time 1, all four already-existing decisions are explicitly declared by observing constant e/ebar=(1,1), with zero bets, zero transfers and zero observation cost. This neutral step conveys no label or empirical evidence; it fixes M=4 under the paper's definition M=max observed decision index, even if a purchase policy never samples an expensive arm. Every receipt stores the four declarations. Purchased blocks start at formal time 2; the simulation RNG's global block epochs remain zero-based and unchanged. Declaration counts remain separate from purchased evidence/draws.

One request obtains h=4 fresh draws from exactly one predictably selected decision. The four-draw products are that block's e/e-bar pair. Block cost is h times its known integer per-draw cost. Choosing the arm and transfer precedes all four draws, so the block remains conditionally valid. The observations and label process satisfy bounded finite horizon/mean/weight assumptions 1–4. Bet sizes remain finite and predictable.

Use paper Equations 13–17 with A_i=Abar_i=0 initially, B=1+sum min(A_i,Abar_i), D_i=(A_i-Abar_i)+ and Dbar_i=(Abar_i-A_i)+. For the selected arm i, lambda=lambdabar=1 and b lies on {0,B/32,...,B}. Thus w_i=D_i+b and wbar_i=Dbar_i+b; other weights/transfers are zero. Update A_i by w_i(e-1) and Abar_i by wbar_i(ebar-1). The single active transfer obeys 0<=b<=B, exactly the shared-wealth restriction in Assumption 6. This is not a hypothesis-specific betting scheme.

At alpha=0.1, enumerate every v in {0,1}^4 and retain it exactly when K(v)=1+sum[v_i A_i+(1-v_i)Abar_i] < 10 (paper Equations 14–15). The primary target is the uniform proportion q(v)=sum(v_i)/4. Preserve the exact finite quality set as well as its interval hull. Coverage means the hidden true quality belongs to that exact set; interval-hull coverage is separately reported and cannot substitute for it. Empty confidence sets are retained, counted as failures and never dropped.

The paper defines empty-set width as zero. Report that raw convention, but use a prospective decision loss of 1 for an empty set and hull width otherwise, to prevent the primary acquisition criterion rewarding an empty set. The loss is bounded in [0,1]. Optimizing this different predictable criterion does not alter the paper's confidence mechanism.

The finite horizon and bounded block increments give a deterministic finite wealth/bet envelope, so the integrability restrictions hold for this authored setting. The producer caches exact Fraction state from observed history. Vectorized float64 objective calculations carry outward-rounded interval enclosures for every input, elementary operation and sum. A global tie candidate is selected only if its membership and every earlier exclusion are certified; otherwise all candidate objectives are computed as Fractions. Hypothetical wealth intervals crossing the strict threshold 10 also force Fraction computation. The independent checker uses original A/Abar Fraction recurrences and the first maximum-of-three surrogate expression. Exact tie sets and their first arm/grid pair must agree. See NUMERICS.md for the full construction; no fixed guessed epsilon replaces error propagation.

The displayed score/forecast values are approximations to the certified or exact decision calculation. Their audit tolerances remain forecast-loss absolute 1e-12 and score/surrogate absolute 1e-10 plus relative 2e-9. State floats are deterministic conversions from exact balances. Entropy uses directed Decimal log enclosures at 80/160/320 digits followed by rational tie comparisons; unresolved choices fail rather than selecting a different arm.

All comparisons use the same binary-vector ordering, strict retention inequality, transfer grid and realized evidence recurrence. Numerical tolerance is only for independently diagnosing a near-boundary result, not replacing < with <=. Any unresolved retention comparison within 1e-10 of the threshold makes the primary result inconclusive. Any negative wealth below -1e-10, illegal cost, missing block or nonfinite quantity likewise makes the primary inconclusive. Tiny negative cancellation is recorded and independently checked; it is not silently repaired into extra spendable wealth.

The implementation stores the algebraically equivalent Equation 16 representation (common wealth and the two nonnegative excesses). On a selected arm, let u=(D_i+b)e, ubar=(Dbar_i+b)ebar and r=min(u,ubar). Then B'=B-b+r, D_i'=u-r and Dbar_i'=ubar-r; its minimum offset changes by r-b. This avoids subtracting nearly equal large evidence sums when computing common wealth. The independent rational/decimal checks reconstruct the original A/Abar recurrence and its candidate-vector wealth.

## Predictive working model and policy actions

For a decision with s observed +1 and f observed -1 draws, the working model is Beta(1+s,1+f). Its four-draw predictive counts have the exact beta-binomial distribution over k=0,...,4. All five count outcomes are integrated, not sampled. This is a working model for choosing actions; misspecification can affect precision, not provide new validity. No hidden p/theta, future uniform draw or unrequested observation is available to it.

For each affordable arm and each transfer, calculate the prospective next confidence set from that count's block-product pair. Integrate its declared loss or the paper's convex surrogate under the same beta-binomial probabilities. For the surrogate, minimize the expectation of the untruncated convex expression Psi_eta in Equation 112, as in the transfer LP of Equation 116, rather than substituting the expectation of its positive part. Use Equation 117 with uniform c_i=1/4 and eta=(1/4)/(10-B) when B<10; eta is fixed from the pre-observation state for every candidate arm, transfer and count outcome; if B>=10 retain the paper's zero-transfer branch and the empty-set failure record. The full sum includes unchanged arms. No code may replace this with the hidden true count distribution.

The following seven policies are declared in advance:

1. **Exact width per cost (proposal).** Jointly select affordable arm and transfer maximizing expected loss reduction divided by the four-draw block cost.
2. **Exact width, cost blind.** Same exact candidate computations and transfer grid; maximize expected loss reduction without dividing by cost.
3. **Surrogate per cost.** Jointly select arm and transfer by expected reduction in the paper's convex width surrogate divided by block cost.
4. **Surrogate, cost blind.** Jointly select arm and transfer by expected surrogate reduction without dividing by cost.
5. **Cyclic + paper transfer.** Visit affordable arms cyclically in fixed model-ID order; for the selected arm minimize the paper's expected surrogate over the 33 transfers.
6. **Least spend + paper transfer.** Select the affordable arm with least cumulative observation spend, then the same paper surrogate transfer.
7. **Predictive entropy per cost + paper transfer.** Select the arm with largest beta-predictive Bernoulli entropy divided by per-draw cost, then the same paper surrogate transfer.

All policy objectives are computed from the same pre-observation state. Ties within the exact rational cutoff 1/10^12 use lower arm ID, then lower transfer-grid index. If all candidate improvements are nonpositive, the policy still selects the best affordable action by its frozen objective/tie rule; it cannot decide to stop selectively to hide a poor state. A final partial block is never purchased. Sampling ends only when no four-draw block fits in the remaining budget. Unspent cost is reported. These myopic policies are proposed heuristics, not cost-optimal solutions.

## Authored regimes, randomness and fixed budget

Every policy receives budget 256 integer cost units. Per-draw costs are (1,2,4,8). Positive effect magnitudes are (0.4,0.3,0.2,0.1), multiplied by scale 1 or 1/2. In the cheap-informative regime these magnitudes align with ascending costs; in the expensive-informative regime their assignment is reversed. Signs are either four independent fair bits or a shared fair bit independently flipped with probability 1/5 for each decision. This gives 2 scales x 2 cost alignments x 2 label-dependence laws = 8 fixed regimes, with 128 independent trajectories per regime.

Set p_i=1/2+sign_i*magnitude_i. The signs/means are hidden. The dependent-label regimes test dependence between correctness labels; they do not test arbitrary time-correlated observation noise. The evaluator's truth is definitionally known in this authored model, not human annotated ground truth for an LLM.

Master seed is 20261128 with NumPy PCG64. Derive each regime/replicate stream from its immutable regime ID and replicate ID before scoring. Each policy receives the same potential fresh uniform vector at global block epoch t, not a per-arm pull index that could reuse a previously exposed shared shock. Realized observations depend on its selected arm's p_i. Future uniforms are accessible only through the oracle request interface. Selection and oracle modules have separate inputs and tests.

There is no data-fitted hyperparameter or favorable regime selection. The four-draw block, 33 transfers, beta prior, alpha, budget, regimes, counts and tie precision are fixed prospectively. Fixture-only timing may motivate a recorded pre-score size amendment. It may not inspect these trajectories' results.

## Primary and uncertainty

For each policy, average terminal declared loss within each regime, then average the eight means equally. Define gain as min_control(mean loss_control)-mean loss_proposal, including all six controls in the minimum. The frozen improvement target is at least 0.05 absolute loss and a positive lower endpoint of the paired 95% bootstrap interval.

Use 2,000 paired bootstrap draws, PCG64 seed 20261129, with NumPy linear 2.5% and 97.5% empirical quantiles. Resample trajectories with replacement separately within each regime, retaining all seven policy outcomes for each sampled trajectory. Re-select the strongest control in every draw. Report all comparator contrasts, not only the winning one. Empty sets remain in the loss/coverage denominator.

Also require complete execution/oracle/wealth/budget checks. Every regime's one-sided 95% exact binomial upper bound for proposal noncoverage must be at most 0.125. This is a finite Monte Carlo acceptance gate with a 2.5-point margin around nominal 10% error, not a new coverage proof. Report point estimates, exact intervals and raw numerators for every policy/regime even if the gate fails. The paper's theorem applies only under its assumptions; our simulations cannot establish uniform validity outside them.

Secondary reports: raw hull width under the paper's empty convention, exact-set/hull coverage, empty rate, budget and number of observed draws, midpoint error among nonempty sets with its missing count, every checkpoint's width/cost curve, zero-transfer/no-stake block counts and CPU time/candidate-evaluation counts. Uniform primary weights are fixed; an explicitly secondary known nonnegative priority vector (1,2,1,4)/8 may be projected from the same retained vectors. Weighted targets and optional-stopping support are existing paper properties, not new research claims.

## Independent validation before and after scoring

Before scoring, independently implement exact Fraction arithmetic for all 16 candidate vectors on short authored streams. Enumerate the complete outcome tree for a two-decision, one-draw, four-epoch fixture, including its true probability mass and prescribed adaptive choices. This short fixture uses alpha=1/2 to exercise varying early-stop times; the study alpha remains 1/10. Verify the conditional e constraints, shared-wealth constraints and exact set inversion. Reproduce the paper's Example 3 probability calculation and the Storey-domination identity over an authored finite grid. Independently check the surrogate with Equation 112's first maximum-of-three expression against the optimized second expression, keeping eta fixed. No fixture may merely restate a production function's output.

The production selector receives only observations/cost/state. Changing hidden p/theta/unrequested uniforms must leave its next action unchanged. Test zero wealth, zero transfer, strict boundary equality, noninteger budget, unaffordable arms, empty sets and tied objectives. Prove the primary comparator ceiling fixture rejects omission of any stronger control. A malformed/missing receipt, repeated request or truncated bootstrap artifact must be rejected.

The post-run checker imports no production selector, confidence-set or observation function. It independently regenerates seeds/uniforms and truth, validates every requested block/cost and its hidden-label exclusion, recomputes all state recurrences/retained vectors/endpoints, checks the selected actions' objective/tie rule and rebuilds every aggregate/coverage gate/bootstrap draw. Compare selected full trajectories to high-precision or rational arithmetic; near-boundary ambiguity is unresolved rather than rounded into favorable coverage. Exact expected probabilities are used only by this audit, never the selection policy.

Freeze code, protocol, environment, source hashes, fixture proofs, exact seed/ID inventory and absence of results before any scored trajectory. The runner must verify the manifest and refuse existing outputs. Separate unavoidable shared-machine CPU observations from theoretical observation cost; no benchmark speedup claim.

## Application and publication

Evidence Ledger is a distinct budget-allocation instrument. Four decision lanes show current evidence, spent cost and surviving correctness labels. A finite replay follows actual saved requested blocks, contracts the quality set, and lets the reader compare the strongest control with the proposal at equal cost. Raw retained-vector and interval tables accompany charts. Selecting an uninformative/expensive regime cannot silently switch to a favorable one.

Preselect the first two replicate IDs in each regime for full public replay, with all seven methods, before outcomes. All remaining numerical aggregates and independently authored code can be public. No upstream PDF/text/figure, unacquired agent patch or private correspondence will ship. Browser what-if fixtures must be visibly authored, have declared assumptions and never masquerade as new agent performance or a certified deployment decision.
