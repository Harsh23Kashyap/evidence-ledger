# Evidence Ledger

**The proposed cost-aware acquisition rule did worse than the strongest control.** In 1,024 authored finite simulations, its mean final uncertainty loss was 0.9065 versus 0.8228 for a cost-blind reconstruction of the paper’s surrogate. The frozen 0.05 improvement target was missed; the paired gain was −0.0837 with a 95% interval of [−0.0916, −0.0762].

Evidence Ledger turns that negative result into an inspectable instrument. Four priced decision strips feed sixteen candidate worlds and their exact retained quality values. A saved replay shows each purchase, transfer and confidence-set change. A separate reader-authored exercise lets you supply a small sequence of blocks and see the update with exact browser rational arithmetic.

- Live site: [Evidence Ledger](https://harsh23kashyap.github.io/evidence-ledger/). Exact-head CI, artifact/served-file checks and performance evidence are recorded in [QUALITY.md](QUALITY.md).
- [Measured findings](FINDINGS.md), [prospective protocol](PROTOCOL.md), [numerical boundary](NUMERICS.md), [execution chronology](EXECUTION.md).
- [Complete scientific result](results/study.json), [7,168 saved trajectory receipts](results/trajectories.jsonl.gz), [independent validation](results/validation.json).
- [Source reading and availability](SOURCE_COVERAGE.md), [licenses](THIRD_PARTY.md), [design contract](UI-SPEC.md).

## Scope

This is independently written work based on Cho, Lindon and Kallus, [Agent Evaluation Without Ground Truth: A Null Proportion Perspective](https://arxiv.org/abs/2611.31539v1). The selected 47-page paper was read completely. The six-member manuscript archive was inventoried and its used equation, availability and README sections inspected; unused bibliography/style files were not read or executed. No runnable author experiment code or data was acquired, so this does not claim to reproduce its original agent trajectories, multi-step rollout LP, NetworkX runtime experiment or Figure 1.

The baseline is the paper’s shared-wealth recurrence and confidence inversion. The extension tests one-step exact-width gain per observation cost against six controls. The eight authored regimes vary signal scale, information-cost alignment and label dependence. Every policy receives 256 cost units, the same hidden setup and fresh global-epoch draws. Optional stopping, shared wealth and post-hoc nonnegative quality weights are existing paper properties, not proposed advances.

The loss is the hull width of the exact retained quality set, with empty sets assigned loss 1. The proposal must beat the strongest of all six controls, with that comparator reselected in every paired bootstrap draw. Full assumptions, negative results, coverage counts and limitations remain visible in the findings and interactive page.

## Audit the saved study

Use Python **3.11.14**, NumPy **2.4.6** and SciPy **1.16.3** for the sealed scientific audit. The validator checks these versions; a different environment is a different execution condition.


For the commands below, first use the isolated research checkout described in the [reproduction guide](presentation/REPRODUCING.md). This branch also contains maintained website and publishing changes.

```sh
python3.11 -m venv .venv
.venv/bin/pip install -r requirements.lock
.venv/bin/python -m src.validate_results
.venv/bin/python -m scripts.check_site
npm test
```

The full audit reconstructs every policy action and observation from the saved seed inventory, checks exact confidence sets and candidate ties, verifies all 31 frozen input paths against their original Git commit, and recounts all 2,000 paired bootstrap draws. It can take several minutes. The shipping checker separately validates the public projection and all 4,234 displayed events.

These commands audit the committed run; they do not launch another acquisition experiment. The source runner rejects existing outputs and requires a separate, current committed-input and output-absence gate. The original input and seal commits remain in Git history. Do not remove or overwrite the committed evidence to make a test pass.

## Build and serve the site

```sh
.venv/bin/python -m scripts.export_site
.venv/bin/python -m scripts.build_site
python3 -m http.server 8829 --directory website
```

The static page uses local OFL fonts, original inline SVG and native controls. No model, telemetry or paid service runs in the browser. The first two replay IDs in each regime were selected before outcomes. The application’s label reveal is educational; its downloaded JSON is public evidence, not a secure blind test.

The authored exercise has a separate 64-unit cap. You choose its outcomes, decision and transfer; it does not enlarge the research sample. Zero immediate gain, empty sets and unaffordable purchases keep their declared behavior rather than receiving a favorable fallback.

## Evidence and publication boundary

The prospective source/protocol files preserve their pre-execution wording because their exact bytes were sealed. Current results are in `FINDINGS.md`; `EXECUTION.md` gives the chronology. The sample size was reduced before scored trajectories from 512 to 128 replicates per regime after authored precision-fallback timing. Its Monte Carlo precision and gate-power limits are disclosed.

Only original code, authored simulation results, numerical/hash records and licensed font assets are intended for publication. Paper/source text, private QA, correspondence and local environment files stay excluded. Browser QA, performance measurements, CI and hosted served-byte proof are distinct evidence states in `QUALITY.md`.  This project implies no author or university affiliation or endorsement.
