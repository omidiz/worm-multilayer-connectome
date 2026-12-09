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
