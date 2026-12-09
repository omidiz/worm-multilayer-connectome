# Research log

Each phase ends with an entry: what was done, results with numbers, exact
commands (with seeds), open questions, next step.

---

## Phase 0 — Project setup (2026-12-09)

**Done**
- Created repository layout (`data/`, `scripts/`, `src/{data,network,models,evaluation}`,
  `notebooks/`, `results/figures/`, `notes/`, `paper/`, `tests/`).
- Wrote `CLAUDE.md` (goal, research question, rules, layout, how to run).
- Pinned dependencies in `requirements.txt`; verified they install and import
  in a fresh Python 3.13 venv. Pins chosen to also support Python 3.11 (Kaggle).
- Added `scripts/download_data.py` and a source registry
  (`src/data/celegans/sources.py`) with **no URLs yet**: every source must be
  verified before a URL is added.
- `.gitignore` keeps `data/` and large binary files out of git.

**Results**
- None (no research performed).

**Commands**
```bash
pip install -r requirements.txt
pytest -q                          # 1 passed
python scripts/download_data.py    # all 9 sources skipped: not yet verified
```

**Open questions**
- Kaggle's current Python version and preinstalled package versions: check on
  first notebook run whether the pins force reinstalls.
- Which exact Hobert-lab publication(s) define the neurotransmitter atlas to use.

**Next step**
- Phase 1: verify each data source (paper DOI + data URL), fill in the
  registry, download, write loaders, check neuron-name consistency.

---

## Phase 1 — Novelty check (2026-12-09)

**Done**
- Systematic search for (a) dynamical/whole-brain models with neuropeptide and/or
  monoamine layers, (b) C. elegans "digital twins" / whole-brain simulations since
  2022, (c) models predicting the Randi 2023 atlas or spontaneous activity,
  (d) forward citations of Bentley 2016, Ripoll-Sánchez 2023 and Randi 2023 that
  combine layers, (e) synaptic sign from expression; lab-by-lab check (Leifer,
  Schafer, Flavell, Zimmer, Hobert, Beets, Samuel, OpenWorm).
- Sources: OpenAlex, PubMed, arXiv, general web search. **Google Scholar blocked
  (HTTP 403 from scholar.google.com)**; bioRxiv pages return 403 to scripts (read via
  PMC copies where available); Europe PMC timed out; Semantic Scholar rate-limited.
- Wrote `notes/lit_review.md` (≈40 papers, layer-coverage table, verdict).

**Results (numbers from the cited papers, not from our code)**
- 522 unique works cite Bentley 2016 / Ripoll-Sánchez 2023 / Randi 2023 (OpenAlex,
  2026-12-09); none found with a dynamical model using all five layers.
- 42 cited DOIs resolved at doi.org (all registered).
- Closest prior work: Creamer, Leifer & Pillow (bioRxiv, unreviewed): wired-only
  connectome-constrained LDS reaches relative correlation 0.92 on held-out atlas
  animals (0.15 vs reproducibility 0.16); fully connected model not better overall,
  better only on 56 extrasynaptic pairs (p = 0.011).
- Verdict: **partly novel** — layers have been combined statically, and wired
  layers dynamically with functional validation, but no dynamical model with
  peptide + monoamine layers validated on functional data was found.

**Commands**
```bash
python scripts/lit_search/openalex_search.py "<query>" --filter from_publication_date:2016-01-01 --n 20
python scripts/lit_search/openalex_search.py --filter cites:W2514803758 --n 200 --page 1   # Bentley 2016
python scripts/lit_search/openalex_search.py --filter cites:W4388424601 --n 200 --page 1   # Ripoll-Sánchez 2023
python scripts/lit_search/openalex_search.py --filter cites:W7111957106 --n 200 --page 1   # Ripoll-Sánchez preprint
python scripts/lit_search/openalex_search.py --filter cites:W4388126567 --n 200 --page 1   # Randi 2023
python scripts/lit_search/pubmed_search.py "<boolean query>" 30
python scripts/lit_search/arxiv_search.py 'abs:elegans AND abs:neuropeptide'
python scripts/lit_search/doi_abstract.py <DOI> ...
```
(Search results change over time; the citation list used is saved in
`notes/lit_search/forward_citations_2026-12-09.txt`.)

**Open questions**
- Full text of Ortega de Farias & Valverde Albacete 2025 (chemical + gap + peptide
  locomotion model) and Lee 2026 (atlas-fitted c302) not obtained.
- OpenWorm DD006 (peptide layer for c302) content not read (page 404).
- Google Scholar not searched (blocked).
- Choice among the reframed research questions (see verdict) is pending the user's
  decision.

**Next step**
- User decides how to adjust the research question; then Phase 2: data acquisition
  and loaders (incl. Randi WT + *unc-31*, Atanas 2023, Dag 2023 serotonin data).
