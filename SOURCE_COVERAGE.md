# Source reading and availability

Intake date: 28 November 2026. No experiment has been run. Local copies below are excluded from public publication.

## Selected paper

Brian M. Cho, Michael Lindon and Nathan Kallus, [Agent Evaluation Without Ground Truth: A Null Proportion Perspective](https://arxiv.org/abs/2611.31539), v1, submitted 23 November 2026. The current [author homepage](https://nathankallus.com/) links this exact lead.

- PDF: 47 pages, 987,368 bytes; SHA256 `f2d89e57c0efda9f6d46adbd56e5f8831a1d970b431f776057d85d86e7b7a088`.
- All 2,233 Poppler layout lines were read in sequential windows 1–270, 271–560, 561–850, 851–1140, 1141–1440, 1441–1750, 1751–2040 and 2041–2233. This includes references, proofs, both tuning algorithms and the complete case-study supplement.
- Figure 1 on page 15 was rendered and inspected. It separately displays expectation-bound estimators and confidence bounds. Its bands are pointwise for each minimum-speedup threshold and agent, at alpha 0.1; they are not a simultaneous threshold comparison.
- The official [HTML version](https://arxiv.org/html/2611.31539v1), its MathML and the original TeX source are retained for equation checks. The Reader environment path was unavailable (`No such file or directory`); Poppler extraction succeeded with `Mismatch between font type and embedded font file`. No missing text was inferred from that warning.
- The arXiv page declares its perpetual nonexclusive distribution license. This does not license our redistribution of the PDF, full text or figure. They remain local.

## Artifact search and limits

The paper says that reproduction code and data are provided with the submission. This is a statement in the manuscript, not an acquired runnable release.

The official arXiv source download returned HTTP 200: 343,392 bytes; SHA256 `6022c28a941bd5a741301f8afb91f76413f188a6877f761a7092670c22246fbd`. Its six members are `00README.json`, the `figures/` directory, `figures/networkx_random_n_bounds.pdf`, `main.bib`, `main.tex` and `shortcuts.sty`. The source archive contains no experiment program or data file. Its README was read through EOF; the TeX availability statement and external links were checked. Bibliography/style files were inventoried but not used or executed.

The full current [first-author homepage](https://bcho.page/) was read through EOF. Its paper entry links arXiv only. The [corresponding author's homepage](https://nathankallus.com/) likewise has no artifact link on this paper entry. Its official CausalML organization repository metadata was checked; no matching null-proportion/agent-evaluation project was present. This bounded search does not prove that no public or privately shared artifact exists.

The NetworkX repository link and starting commit identify the original code base, not the authors' agent patches, timing pairs or inference scripts. Running a fresh NetworkX speed-up experiment would not reproduce the reported Opus/Haiku trajectories. No such experiment, paid model call or upstream program execution is planned.

There is consequently no selected upstream experiment code whose execution or redistribution we can presently justify. The proposed implementation will be independently authored from the mathematical mechanism, using explicitly authored finite simulations. It will not reproduce Figure 1, the agents or the right-Haar runtime experiment.

## Official affiliation and contact

The current [personal homepage](https://nathankallus.com/) identifies an associate professor at Cornell Tech/Cornell University, lists `kallus@cornell.edu`, and links its PhD-recruitment sentence to [Cornell Tech PhD studies](https://tech.cornell.edu/programs/phd/phd-studies/). The relevant homepage introduction, group/recruitment block and paper entry were read; its other 181 publication records are outside this project's selected-source scope.

The Cornell PhD page's program/admissions section explains that Cornell Tech PhD students enter the Cornell PhD process and are located according to their advisor. The general invitation does not establish a master's research opening, supervision commitment or application status. No cold-contact ban was observed in these inspected blocks. No message, form, application or SOP change has been sent or submitted.

## Mathematical boundary used in the proposal

The paper already supports data-dependent stopping, dependent decisions, post-trajectory nonnegative target weights and predictable transfers from shared wealth. Those properties are baseline mechanisms, not our advancement.

The proposed advancement is a prospective **evidence-acquisition policy under unequal observation costs**. Its coverage can inherit the existing theorem only if the exact conditional e-value restrictions, predictability and wealth constraints remain true. The simulation's labels and observation law are authored and known to the evaluator; they never become an agent benchmark or observed field-performance result.
