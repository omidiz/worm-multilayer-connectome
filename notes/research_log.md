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
