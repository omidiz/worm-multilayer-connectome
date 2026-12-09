# Modelling and engineering decisions

Format: date — decision — reason — alternatives considered.

---

- **2026-12-09 — Species-agnostic core, species-specific loaders.**
  Loaders live in `src/data/<species>/`; `src/network`, `src/models`,
  `src/evaluation` operate on neuron lists + arrays only.
  *Reason:* allow adding Drosophila (or others) later without touching model code.

- **2026-12-09 — Dependency pins target Python >= 3.11.**
  numpy 2.4.x, scipy 1.17.x and networkx 3.6.x are the newest releases that
  still support Python 3.11 (numpy 2.5, scipy 1.18, networkx 3.7 require 3.12).
  *Reason:* Kaggle Notebooks may run Python 3.11; pins must install there.

- **2026-12-09 — pandas 3.x.**
  *Reason:* new project, no legacy code; copy-on-write semantics avoid silent
  chained-assignment bugs. *Alternative:* pandas 2.x if Kaggle conflicts arise.

- **2026-12-09 — Data source URLs are added only after verification.**
  *Reason:* project rule against invented data/citations; the download script
  skips unverified sources and fails loudly (reporting the host) on errors.

- **2026-12-09 — Literature search without Google Scholar.**
  Google Scholar returned HTTP 403; OpenAlex (which indexes bioRxiv and arXiv),
  PubMed, arXiv and general web search were used instead, plus forward-citation
  lists from OpenAlex. *Reason:* only reachable programmatic sources; limitation
  recorded in notes/lit_review.md.

- **2026-12-09 — Citation verification standard.**
  Each DOI is resolved at doi.org and its content read via the most accessible copy
  (PMC/arXiv full text, else OpenAlex/PubMed abstract). The access level (FT / AB /
  MD) is recorded per entry. *Reason:* several publishers and bioRxiv block scripted
  access; recording the level keeps claims traceable.

- **2026-12-09 — Creamer et al. (connectome-constrained LDS) is the baseline to beat.**
  *Reason:* closest prior work; same data (Randi 2023), held-out animals and
  shuffled-connectome control. Any multilayer model must report gain over it with
  the same splits.

- **2026-12-09 — Build on Creamer et al.'s LDS instead of a new model class.**
  *Reason:* strongest published wired-only baseline on the same data; using their
  code, split and metric makes the layer comparison like for like.
  *Alternative:* own nonlinear rate model (kept as possible exploratory work).

- **2026-12-09 — Wireless layers enter as extra mask entries of W; sign as bound
  constraints in the M-step.**
  *Reason:* keeps the model class identical, so any gain is due to the layer's
  structure, not to a different model family.

- **2026-12-09 — Warm-start all augmented models from the fitted M0 with the same
  number of EM iterations (proposed, awaiting approval).**
  *Reason:* ~40 h per full fit (Creamer README) × ~147 fits is infeasible on CPU;
  the same warm-start for real and shuffled layers keeps the comparison fair.

- **2026-12-09 — *unc-31* data used only as test data; H3 uses a lesion of a
  WT-trained model.**
  *Reason:* avoids fitting on few mutant animals and keeps *unc-31* fully held out.
  Because *unc-31* also affects monoamine release, peptide vs monoamine separation
  comes only from layer-specific lesions (secondary analysis H3s).

- **2026-12-09 — Short-range peptide layer as primary range (proposed).**
  *Reason:* lowest density among Ripoll-Sánchez ranges (0.34 vs 0.44 mid), so
  fewest added parameters; mid/long are secondary. Peptide layers are dense, so
  the all-pairs comparison is expected to be close to Creamer's fully connected
  model; hence H2 targets NOWIRE pairs.
