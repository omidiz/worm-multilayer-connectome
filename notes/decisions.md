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
