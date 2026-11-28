# Feasibility before implementation

Status: paper/source intake complete; protocol awaiting mathematical review. No real or simulated outcome scoring has occurred.

The archived card proposed cost weights and optional stopping. Reading all 47 pages shows that both are already central to the paper. The useful next question is operational: if one evidence block costs eight times another, which decision should receive the next observation block, and how should its shared-wealth transfer be chosen?

The current public source archive contains only the manuscript materials, despite its statement that code and data accompany the submission. There is no acquired author implementation or NetworkX trajectory to replay. A bounded mechanism reconstruction is feasible: four binary decisions permit exact enumeration of every label vector, the observation model has only five possible outcomes per four-draw block, and the paper's published 33-point transfer grid can be integrated exactly rather than approximated with a working-model Monte Carlo sample.

The proposed application, Evidence Ledger, will show four decisions competing for a fixed observation budget. A reader can replay actual frozen simulation paths, inspect which candidate label vectors survive, and see the difference between the confidence set, its interval hull and a guessed point label. A separate authored assumption-failure example will explain why invalid evidence cannot be repaired by attractive interval graphics.

All simulation data and new implementation code can be owned and published. No model, GPU, paid API, personal data, source-text redistribution or upstream code execution is required. The original paper and source archive remain local. The CPU bound is eight frozen regimes, 128 trajectories each, seven policies and at most 64 four-draw blocks per policy. Most policies have fewer affordable blocks. Vectorized evaluation of 16 label vectors and 33 transfer values should be feasible; a fixture-only runtime check will precede the freeze. Any reduction of the declared study size must occur before scoring and be recorded rather than chosen from favorable outcomes.

Primary risk: maximizing immediate width reduction can consume shared wealth too aggressively or prefer inexpensive but uninformative observations. Strong cost-aware surrogate and exploration controls are therefore required. A negative result is an acceptable outcome. No claim of a new coverage theorem, optimal allocation or full paper reproduction is intended.
