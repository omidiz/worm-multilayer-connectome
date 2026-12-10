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

---

## Phase 1b — Plan revision and preregistration draft (2026-12-09)

**Decision (user):** core paper = (a) nested layer contributions vs matched
shuffled layers + (b) *unc-31* causal test. Timescale/spontaneous-activity
extension is out of scope for now.

**Done**
- CLAUDE.md: research questions rewritten as (a) and (b); approach now builds on
  Creamer et al.'s connectome-constrained LDS; new Phase 4 = reproduce Creamer et
  al. on the same data and split, then add layers inside that framework; rule that
  test animals and *unc-31* data stay locked until all preregistered fits finish.
- `notes/preregistration.md` v0.1 (DRAFT, awaiting approval): H1 (sign), H2a/H2b
  (peptide, monoamine), H3 (*unc-31* lesion test); primary metric (held-out STAM
  correlation, differences between models); subsets ALL / NOWIRE / UNCDIFF;
  complete list of 7 real models + 7 nulls (+2 released reference models);
  paired hierarchical bootstrap, Holm over 4 primary tests, BH for secondary;
  decision rules helps / hurts / no evidence (with equivalence at SESOI); power
  analysis plan; reproduction criterion; compute feasibility section.
- Phase 1 follow-ups:
  - Ortega de Farias 2025: full text read — student programme report, not
    peer-reviewed, qualitative only.
  - Lee 2026: full text still blocked (www.biorxiv.org Cloudflare challenge,
    HTTP 403, also for the JATS XML).
  - OpenWorm DD006 read: *proposed* (2026-02-14), not implemented; plans a
    peptides-ON/OFF vs WT−*unc-31* correlation test (target r > 0.3) in c302,
    without shuffled nulls or held-out animals.
  - Creamer et al. code: public, MIT, commit bba43302d50a; includes released
    trained models and exact split logic; ~40 h per fit on a desktop (README).
  - Randi data on OSF e2syt (WT and *unc-31* exports, checksums recorded);
    Creamer's preprocessed data on OSF qxhjd.
  - Crossref metadata of 12 core papers matches lit_review.md.

**Results**
- No data downloaded, no models fitted (by design).

**Commands**
```bash
python scripts/lit_search/crossref_check.py 10.1371/journal.pcbi.1005283 10.1016/j.neuron.2023.09.043 10.1038/s41586-023-06683-4 10.1101/2024.09.22.614271 10.1016/j.celrep.2023.113058 10.7554/elife.95402.3 10.1016/j.cell.2021.06.023 10.1038/s41586-019-1352-7 10.1038/s41586-021-03778-8 10.1016/j.cell.2023.07.035 10.1371/journal.pcbi.1007974 10.1103/6wgv-b9m6
git clone --depth 1 https://github.com/Nondairy-Creamer/creamer_lds_2024   # read-only inspection, commit bba43302d50a
git clone --depth 1 https://github.com/openworm/openworm_docs && git -C openworm_docs fetch --depth 1 origin integrate-design-documents
curl -s https://api.osf.io/v2/nodes/e2syt/files/osfstorage/   # file list + sha256
curl -s https://api.osf.io/v2/nodes/qxhjd/files/osfstorage/
```

**Open questions (need user decision; marked [DECIDE] in the preregistration)**
- NOWIRE definition (no wired path of length ≤ 2) vs literal "no path".
- Primary peptide range = short.
- S = 20 shuffles (minimum 10) and warm-start fitting with fixed K EM iterations,
  because full refits (~40 h each) × ~147 fits are infeasible on Kaggle CPU.
- SESOI = 10% of subset reproducibility (P1–P3), 0.10 for P4.
- Whether a simulation-based positive control is allowed (uses simulated data).

**Next step**
- After approval: freeze preregistration (tag `prereg-v1`), then Phase 2 (data
  download + loaders) and the power analysis immediately after loading the atlas.

---

## Session summary and handover (2026-12-09, end of session)

**State of the project:** setup, novelty check and preregistration draft are done.
No research data have been downloaded and no model has been fitted.
The preregistration is **not frozen**: it waits for the user's decisions.

**What was done this session (commits 7d266a4, cb5a954, e097b20)**
1. Phase 0: repository layout, CLAUDE.md, pinned requirements (Python ≥ 3.11),
   `.gitignore`, download-script skeleton with an empty (unverified) source registry.
2. Phase 1 novelty check: OpenAlex, PubMed, arXiv and web search; Google Scholar
   blocked (HTTP 403). `notes/lit_review.md` covers about 40 papers with a
   layer-coverage table.
3. User decision: the core paper is (a) nested layer contributions tested against
   matched shuffled layers, plus (b) the *unc-31* causal test. The
   spontaneous-activity / timescale extension is deferred.
4. CLAUDE.md rewritten around reproducing Creamer et al.'s connectome-constrained
   LDS. Added `notes/preregistration.md` v0.1 (draft).
5. Phase 1 follow-ups: Ortega 2025 read; OpenWorm DD006 read; Creamer code and
   OSF data located; Crossref metadata check.

**Results with numbers (all from the literature or metadata, none from our models)**
- Literature search:
  - 522 unique works cite Bentley 2016, Ripoll-Sánchez 2023 or Randi 2023
    (OpenAlex, 2026-12-09).
  - 42 cited DOIs resolve at doi.org.
  - 12 of 12 core papers match their Crossref metadata.
- Novelty verdict: partly novel. No dynamical model found that combines the
  peptide and monoamine layers with the wired layers and is validated on
  functional data.
- Closest prior work, Creamer, Leifer & Pillow (bioRxiv, unreviewed): a
  wired-only connectome-constrained LDS.
  - On held-out animals: STAM correlation 0.15 vs train–test reproducibility 0.16
    (relative correlation 0.92).
  - The fully connected model was no better overall, but was better on 56
    extrasynaptic pairs (p = 0.011).
  - Held-out neuron reconstruction: mean r = 0.30.
- Randi et al. 2023: 23,433 measured pairs. 53 pairs are functionally connected in
  wild type but not in *unc-31* (conservative lower bound).
- Creamer code: MIT licence, commit bba43302d50a. Split: 80 training / 30
  held-out recordings. README estimate: ~40 h per fit on a desktop, ~10 h on 10 CPUs.
- Data available on OSF:

  | Project | File | Contents | Size |
  |---|---|---|---|
  | e2syt | `exported_data.tar.gz` | wild type | 523 MB |
  | e2syt | `exported_data_unc31.tar.gz` | *unc-31* | 85 MB |
  | qxhjd | `2025_creamer_lds.zip` | Creamer's preprocessed data | 162 MB |

  SHA-256 checksums are in the preregistration.
- OpenWorm DD006: status "Proposed", dated 2026-02-14, not implemented. It plans
  a peptides-ON/OFF vs WT−*unc-31* test (target r > 0.3) without shuffled nulls or
  held-out animals.
- Peptide-layer densities (Ripoll-Sánchez): short range 0.3437, mid range 0.4429.
  These dense layers approach the fully connected regime.
- Planned workload: 7 real models + 7 null models × S shuffles.
  - S = 20 → 147 fits; S = 10 → 77 fits.
  - At ~40 h per fit, full refits are infeasible on CPU.

**Open problems**
1. **Compute.** The study is infeasible with full refits. Proposed fix: warm-start
   all augmented models from the fitted M0, run the same K EM iterations for every
   model, and use S = 20 (minimum 10). This needs approval and a timing benchmark
   (Phase 4).
2. **Statistical power is unknown.** The atlas is noisy (reproducibility ≈ 0.16),
   and the *unc-31* animal count and per-pair event counts are not yet known. The
   UNCDIFF subset (H3) may be small. The power analysis must run right after the
   data are loaded.
3. **Five [DECIDE] items** in `notes/preregistration.md` need the user's answer:
   - the NOWIRE definition (no wired path of length ≤ 2);
   - short range as the primary peptide range;
   - S and the warm-start approach;
   - SESOI (10% of subset reproducibility for H1/H2, 0.10 for H3);
   - whether a simulation-based positive control is allowed.
4. **Competition risk.** OpenWorm DD006 publicly plans a similar *unc-31* test. Our
   distinguishing features are matched-shuffle nulls, held-out evaluation, a
   like-for-like comparison with Creamer, and peptide/monoamine separation.
5. **Gaps in the literature check:**
   - Lee 2026 full text not obtained (www.biorxiv.org returns a Cloudflare
     challenge, HTTP 403).
   - Google Scholar was never searched (HTTP 403).
6. **Source choices still open:**
   - Monoamine layer: Ripoll-Sánchez 2023 network vs Bentley 2016.
   - Receptor gene lists for the sign rule (cation vs anion channels).
   - Both must be recorded in decisions.md before any fitting.
7. **Licence.** The OSF projects carry no licence; this needs clarifying before any
   redistribution.

**Exact next step**
1. The user answers the five [DECIDE] items in `notes/preregistration.md`.
2. Update the preregistration to v1 and freeze it:
   ```bash
   git tag prereg-v1 && git push origin prereg-v1
   ```
3. Start Phase 2:
   - fill the verified OSF URLs and SHA-256 checksums into
     `src/data/celegans/sources.py`;
   - download the Creamer preprocessed data and the *unc-31* export with
     `python scripts/download_data.py --only randi2023 creamer2025`;
   - write the loaders.
4. Run the preregistered power analysis immediately after the data are loaded,
   before any model fitting.

---

## Phase 1c — Compute infrastructure for remote runs (2026-12-09)

**Done**
- User decision: all computation runs on Kaggle Notebooks (or the user's machine,
  a cluster, Colab), not in the Claude Code session; results are pushed to GitHub.
- `scripts/run_job.py`: runs one script as a recorded job (exact command, seed,
  git commit, hardware, package versions, timings, log, output SHA-256 in
  `results/runs/<run_id>/run.json` + `summary.md`); time budget with clean stop;
  `--mpi N`; `--push` commits and pushes the run folder.
- `notebooks/kaggle_runner.ipynb`: clone → install → optional download → run
  `JOBS` → push after each job. Token from the Kaggle/Colab Secret `GITHUB_TOKEN`.
- `src/compute.py` (cores incl. cgroup quota, BLAS threads, `parallel_map`,
  `spawn_seeds`, optional GPU, deadline), `src/checkpoint.py` (atomic, resumable),
  `src/publish.py` (token-safe push with rebase retries), `scripts/check_env.py`.
- CLAUDE.md engineering rules: "CPU only" replaced by all-cores + optional GPU;
  resumable long jobs; no redistribution of third-party raw data.

**Results**
- Unit tests: 14 passed (`pytest -q`), including a push to a local bare remote
  and a runner timeout test. No research computation.
- Local smoke test only (Claude Code container, 4 cores; not a project result):
  `run_job.py -- scripts/check_env.py --seed 0 --n 1000` finished with status ok.

**Commands**
```bash
pytest -q
python scripts/run_job.py -- scripts/check_env.py --seed 0 --n 1000
```

**Open questions**
- Persistent checkpoint storage across Kaggle sessions (Phase 4).
- mpi4py version pin and Open MPI install on Kaggle (Phase 4, with the
  reproduction).

**Next step**
- User: add the `GITHUB_TOKEN` secret, import the notebook and run
  `scripts/check_env.py --seed 0` on Kaggle CPU (and GPU) to record the platform.

---

## Phase 1d — Preregistration draft v0.2 (2026-12-09)

**Done**
- User decided the five [DECIDE] items and further changes; applied in
  `notes/preregistration.md` v0.2 (DRAFT, not frozen), reasons in
  `notes/decisions.md`, new sources in `notes/lit_review.md`.
- Source checks (metadata and file listings only; no analysis data downloaded):
  Ripoll-Sánchez per-couple peptide networks (figshare, 92 couples × 3 ranges)
  and monoamine aggregate network (GitHub, MIT, commit 6689619); Fenyves 2020
  EleganSign supplementary data list; Creamer mask construction (4 NemaNode
  files, OR-combined).

**Results**
- No data analysed, no models fitted.
- Found: the monoamine network is published only as an aggregate; the aggregate
  file's off-diagonal density (0.0315, 2,881 non-zero entries) differs from the
  paper's 0.0236 — to resolve in Phase 2.

**Open questions for the user ([CONFIRM] in the preregistration)**
- Minimum S = 20 shuffles (target ≥ 50).
- SESOI reproducibility measured within training animals (not train vs test).

**Next step**
- User approves the diff → freeze v1, tag `prereg-v1`, push → Phase 2.

---

## Phase 1e — Preregistration frozen (2026-12-09)

**Done**
- User approved v0.2 with four amendments; applied and frozen as
  `notes/preregistration.md` v1, git tag `prereg-v1`.
- Amendment 1 required a feasibility check of rebuilding the published
  Ripoll-Sánchez peptide layers from expression × range mask. Static network
  files only (figshare items 24187119 and 24187113, and the authors' GitHub
  repository at commit 6689619), downloaded to a scratch folder outside the
  repository, not to `data/`.

**Results**
- Rebuild check: 92 / 92 couples are binary peptide × receptor outer products;
  92 / 92 short-range and 92 / 92 mid-range couple matrices equal the long-range
  matrix times the rebuilt anatomical mask exactly; no gene inconsistencies;
  short-, mid- and long-range aggregates equal the sums of couple matrices.
  Short-range off-diagonal density 0.3444 (302 neurons).
  Output: `results/prereg/ripoll_rebuild_check.json`
  (sha256 a10c3233c9cc293f53160910d8dd3d0b90691a065edcdb398cf758fbc0accf73).
- No activity data downloaded or opened; `data/` contains only its README.

**Commands**
```bash
python -I scripts/prereg_checks/ripoll_rebuild_check.py --figshare <dir with figshare CSVs> --repo <Neuropeptide-Connectome clone @ 6689619> --out results/prereg/ripoll_rebuild_check.json
```

**Open questions**
- Monoamine per-couple rebuild (needs the Pereira et al. 2015 source-neuron
  table) and the monoamine density discrepancy (0.0315 in the file vs 0.0236 in
  the paper): Phase 2.

**Next step**
- Phase 2 (next session): download Creamer's preprocessed data, the Randi
  exports (*unc-31* checksummed and locked), write loaders, compute SESOI and the
  analytic power analysis; then Phase 3 layers and the simulated controls,
  reported to the user before any real fit.

---

## Phase 1f — First Kaggle run: platform check (2026-12-09)

**Done**
- User ran `notebooks/kaggle_runner.ipynb` on Kaggle (CPU, no accelerator) with
  `scripts/check_env.py --seed 0`; the run was recorded and pushed to `main`
  (commit d12596f, `results/runs/20261209T183657Z_check_env_seed0_a0c0a40/`).
- The job reported status *failed*: serial and parallel `parallel_map` results
  were not bitwise identical. Cause: a defect in our code (different BLAS thread
  counts in serial and parallel mode), not the platform. Fixed in
  `src/compute.py`; new unit test; `check_env.py` now also reports the maximum
  relative difference.
- pip dependency-conflict warnings on Kaggle (pins vs Kaggle's preinstalled
  packages): runner now installs the pins into a clean venv.

**Results (engineering, from the run's run.json / check_env.json; not research results)**
- Kaggle CPU session: 4 usable cores (cgroup limit 4.0), Intel Xeon @ 2.20 GHz,
  31.35 GB RAM, no GPU; Python 3.13.18; OpenBLAS 0.3.31 (Haswell, pthreads);
  numpy 2.4.6 as pinned; PyTorch 2.11.0+cpu preinstalled.
- 2000 × 2000 float64 matmul: 0.563 s with 1 thread, 0.295 s with 4 threads
  (speedup 1.91).
- Unit tests after the fix: 15 passed. Local re-check of the fixed script
  (Claude Code container, not Kaggle): identical results, max relative
  difference 0.

**Commands**
```bash
python scripts/run_job.py --time-budget-h 11.48 --push --branch main -- scripts/check_env.py --seed 0   # on Kaggle, via the notebook
pytest -q
```

**Open questions**
- BLAS speedup on 4 threads is 1.9×, which may mean the 4 vCPUs are 2 physical
  cores with hyper-threading; to be taken into account in the Phase 4 benchmark
  (MPI ranks vs threads).

**Next step**
- User merges this branch into `main` and reruns the notebook with
  `scripts/check_env.py --seed 0` to confirm the fix on Kaggle.

---

## Phase 1g — Fixed Kaggle notebook (2026-12-09)

**Done**
- `notebooks/kaggle_runner.ipynb` reduced to two fixed cells (pull `main`, run
  `scripts/remote_runner.py`); jobs now listed in `kaggle/jobs.toml`; runner logic
  (clean venv, install, downloads, jobs, push) in `scripts/remote_runner.py`.
- Tests: 17 passed (`pytest -q`), incl. jobs-file parsing and a dry run.

**Next step**
- User: merge into `main`, import the notebook into Kaggle once, attach the
  `GITHUB_TOKEN` secret, Run All. `kaggle/jobs.toml` currently runs
  `scripts/check_env.py --seed 0` to confirm the parallel_map fix on Kaggle.

---

## Session summary and handover (2026-12-09, end of second session)

**State of the project:** Phase 1 is complete; the preregistration is frozen
(v1). Compute infrastructure for Kaggle is in place. **No research data
downloaded, no model fitted, nothing in `data/` opened.** Phase 2 not started.

**What was done this session**
1. Compute infrastructure (commit bfd8f51): `scripts/run_job.py` (recorded,
   pushed jobs), `src/compute.py` (all cores, BLAS threads, `parallel_map`,
   optional GPU, deadline), `src/checkpoint.py`, `src/publish.py`,
   `scripts/check_env.py`.
2. Preregistration v0.2 (eb3b52a) from the user's decisions on the five
   [DECIDE] items, then v1 with four amendments, **frozen** (76a2364). Key
   content:
   - wireless layers with one gain per peptide– or monoamine–receptor couple;
   - shuffles by neuron-label permutation, in the order permute → range mask →
     remove wired pairs → ±5% density check;
   - primary test: paired hierarchical bootstrap of real − mean(shuffles);
   - SESOI measured within the training animals; TOST with three outcomes;
   - simulated positive and negative controls;
   - exact UNCDIFF and H3 algorithms; *unc-31* data locked until unlock;
   - minimum S = 20 shuffles, with a stop rule if that is infeasible.
3. Source checks:
   - The Ripoll-Sánchez monoamine network is published, but only as an
     aggregate (GitHub, MIT licence, commit 6689619).
   - EleganSign sign predictions are in the Fenyves 2020 supplementary data.
   - Creamer's mask is built from 4 NemaNode files, OR-combined.
4. First Kaggle run (pushed to `main`, d12596f): failed because of a
   `parallel_map` thread-count defect in our code. Fixed in 0e130a3, which also
   switched the runner to a clean venv.
5. Fixed two-cell Kaggle notebook with the job list in `kaggle/jobs.toml`
   (0497552).
6. PR https://github.com/omidiz/worm-multilayer-connectome/pull/1 merged;
   PR https://github.com/omidiz/worm-multilayer-connectome/pull/2 (fix + fixed
   notebook) is open.

**Results with numbers**
- Rebuild check of the Ripoll-Sánchez peptide layers (static files only):
  - 92/92 couple networks are binary peptide × receptor outer products.
  - Short and mid range equal long range × the rebuilt anatomical mask exactly
    (92/92 each).
  - The aggregates equal the sums of the couple networks.
  - Short-range off-diagonal density: 0.3444.
  - Output: `results/prereg/ripoll_rebuild_check.json`.
- Monoamine aggregate file: 2,881 non-zero entries, off-diagonal density
  0.0315; the paper reports 0.0236 (unresolved).
- Kaggle CPU platform (engineering, from `run.json`):
  - 4 cores (cgroup limit 4.0), Xeon @ 2.20 GHz, 31.35 GB RAM, no GPU.
  - Python 3.13.18, OpenBLAS 0.3.31.
  - 2000 × 2000 matmul: 0.563 s with 1 thread, 0.295 s with 4 threads
    (speedup 1.91).
- Unit tests: 17 passed.

**Open problems**
1. Tag `prereg-v1`: this session's git proxy refused the tag push (HTTP 403),
   but the tag is now on GitHub, pointing to the frozen commit
   76a2364e7053e1356417f1ce89875eab8732dac9 (checked with `git ls-remote`).
   Resolved.
2. The fix (0e130a3) is not yet confirmed on Kaggle: it needs PR #2 merged and a
   Kaggle run of `scripts/check_env.py --seed 0`.
3. Kaggle shows 1.9× BLAS speedup on 4 vCPUs, which suggests 2 physical cores.
   Consider this in the Phase 4 benchmark (MPI ranks vs threads).
4. Checkpoint persistence across Kaggle sessions (Phase 4).
5. mpi4py and Open MPI pins on Kaggle (Phase 4).
6. Monoamine data checks (Phase 2):
   - The per-couple rebuild needs the Pereira et al. 2015 source-neuron table
     (DOI to open and record).
   - The density discrepancy above.
7. OSF projects and Ripoll-Sánchez figshare items carry no licence: never
   redistribute them.

**Exact next step**
1. User merges PR #2.
2. User imports `notebooks/kaggle_runner.ipynb` into Kaggle once, attaches the
   `GITHUB_TOKEN` secret and presses *Run All*. Expected:
   `results/runs/<id>_check_env_seed0_*` with status `ok` and
   `identical_results: true`.
3. Phase 2 (next session):
   - Fill verified URLs and SHA-256 checksums into `src/data/celegans/sources.py`.
   - Write loaders with the test-set lock.
   - Download via `kaggle/jobs.toml` (`download = [...]`): Creamer's
     preprocessed data; the *unc-31* export (checksum and metadata only).
   - Compute SESOI and the analytic power analysis (training animals only).

---

## Phase 1h — Kaggle check confirmed; venv fix (2026-12-09)

**Done**
- PR https://github.com/omidiz/worm-multilayer-connectome/pull/2 and
  https://github.com/omidiz/worm-multilayer-connectome/pull/3 merged into `main`.
- User ran the fixed two-cell notebook on Kaggle (CPU, no accelerator) with
  `scripts/check_env.py --seed 0`; run pushed to `main` (commit 400167a,
  `results/runs/20261209T185051Z_check_env_seed0_dcb5489/`).
- Found in the notebook output: `python -m venv` failed (no `ensurepip` on
  Kaggle), so the runner silently used the platform Python. Fixed in
  `scripts/remote_runner.py` (venv `--without-pip` + pip bootstrapped by the
  platform pip; stop instead of silent fallback unless
  `allow_platform_python = true`); `run.json` now records `python_env`.
  Reasons in `notes/decisions.md`.

**Results (engineering, not research results)**
- Run status ok; `parallel_map` serial vs 4 workers: `identical_results: true`,
  max relative difference 0.0 — the 0e130a3 fix is confirmed on Kaggle.
- 2000 × 2000 float64 matmul: 0.550 s with 1 thread, 0.287 s with 4 threads
  (speedup 1.92); 32 parallel_map tasks: 1.94 s serial, 1.45 s parallel
  (includes process start-up).
- This run used the platform Python 3.13.18 (with the pinned versions installed
  into it), not a clean venv.
- Unit tests: 19 passed. The no-ensurepip venv route was also exercised for real
  in the Claude Code container (first route forced to fail): venv created, pip
  26.3 bootstrapped into it.

**Commands**
```bash
python scripts/run_job.py --time-budget-h 11.50 --push --branch main -- scripts/check_env.py --seed 0   # on Kaggle, via the notebook
pytest -q
```

**Open questions**
- Kaggle setting "Persistence: Files only" is on; relevant for checkpoint
  persistence across sessions (Phase 4).

**Next step**
- User merges this branch and reruns the notebook (same `check_env` job);
  expected: no venv error, `run.json` → `python_env.in_venv = true`, `torch`
  absent from `packages`.
- Then Phase 2: source URLs and checksums, loaders with the test-set lock,
  downloads via `kaggle/jobs.toml`, SESOI and analytic power.

---

## Phase 1i — Clean venv confirmed on Kaggle; platform sitecustomize (2026-12-09)

**Done**
- PR https://github.com/omidiz/worm-multilayer-connectome/pull/4 merged; user
  reran the notebook (run pushed as a246e18,
  `results/runs/20261209T185957Z_check_env_seed0_1d7e72a/`).
- The no-ensurepip route worked on Kaggle: `python -m venv` failed again, the
  runner created the venv `--without-pip` and bootstrapped pip.
- New finding in the notebook output: every command run with the venv Python
  printed `Error in sitecustomize; ... ModuleNotFoundError: No module named
  'wrapt'`, i.e. Kaggle's own `sitecustomize.py` was found and started inside
  our venv (it needs `wrapt`, which is not in our pins, so it stopped at that
  import). Change: the runner now removes `PYTHONPATH`, `PYTHONHOME` and
  `PYTHONSTARTUP` for every venv command, prints where the platform's
  `sitecustomize` and these variables point, and `run.json` records
  `python_env.sitecustomize` (the file the job's Python would import at
  start-up) and `python_env.import_path_env`.

**Results (engineering, from the run's run.json; not research results)**
- Status ok; `python_env.in_venv = true` (`/tmp/worm-venv/bin/python`, base
  `/usr`, Python 3.13.18); all 13 pinned packages at the pinned versions;
  `torch` and `mpi4py` absent — the job ran with exactly the pinned set.
- `parallel_map` serial vs 4 workers: identical results, max relative
  difference 0.0. Matmul 2000 × 2000: 0.560 s (1 thread), 0.286 s (4 threads),
  speedup 1.96.
- The `wrapt` message did not change any result (status ok, identical results),
  but it means platform code runs at start-up of every job.
- Unit tests: 19 passed.

**Open questions**
- Where Kaggle's `sitecustomize.py` lives is not known yet. If it is reached
  through `PYTHONPATH`, the change above removes it; if it sits in the base
  Python's own library folder (as in the Claude Code container:
  `/usr/local/lib/python3.13/sitecustomize.py`), a venv still finds it and the
  message will remain. The next run's runner output and `run.json` will show
  which; only then decide whether more is needed.

**Next step**
- User merges and reruns the notebook (same `check_env` job). Check
  `python_env.sitecustomize` and the runner's `platform sitecustomize` line.
- Then Phase 2.

---

## Phase 1j — Platform sitecustomize located and blocked (2026-12-09)

**Done**
- PR https://github.com/omidiz/worm-multilayer-connectome/pull/5 merged; user
  reran the notebook (run pushed as a44fb50,
  `results/runs/20261209T190356Z_check_env_seed0_c0ae175/`).
- The runner output answered the Phase 1i question: Kaggle's
  `PYTHONPATH=/kaggle/lib/kagglegym:/kaggle/lib` (now removed for the venv), but
  the `sitecustomize.py` is `/usr/lib/python3.13/sitecustomize.py`, in the base
  Python's library folder, which a venv still reads; the `wrapt` message stayed.
- Change: the runner writes `worm_no_platform_sitecustomize.pth` into the
  venv's site-packages; it registers an empty `sitecustomize` module before
  Python would import the platform file, so that file is not run. `run.json`
  now records `python_env.sitecustomize` as `{found, status}` (file found;
  whether it ran, was blocked, or failed at start-up).

**Results (engineering, from the run's run.json; not research results)**
- Status ok; `in_venv = true`; `import_path_env` all null (PYTHONPATH removal
  works); `sitecustomize = /usr/lib/python3.13/sitecustomize.py`; `torch`
  absent; `parallel_map` identical results (max relative difference 0.0);
  matmul speedup 1.96 on 4 threads.
- Claude Code container (not Kaggle): in a real venv with the stub, `run_job`
  records `status = "blocked by an empty stand-in"`; without it the base
  Python's `sitecustomize.py` runs. Unit tests: 20 passed (new test builds a
  real venv and checks that no sitecustomize file runs and nothing is printed
  to stderr).

**Next step**
- User merges and reruns the notebook. Expected: no `wrapt` message;
  `python_env.sitecustomize.status = "blocked by an empty stand-in"`.
- Then Phase 2.

---

## Phase 1k — Kaggle environment confirmed clean (2026-12-09)

**Done**
- PR https://github.com/omidiz/worm-multilayer-connectome/pull/6 merged; user
  reran the notebook (run pushed to `main`,
  `results/runs/20261209T190906Z_check_env_seed0_c4cb402/`, code commit c4cb402).

**Results (engineering, from the run's run.json; not research results)**
- Status ok; no `sitecustomize` / `wrapt` message in the notebook output.
- `python_env`: `/tmp/worm-venv/bin/python` (base `/usr`, Python 3.13.18),
  `in_venv = true`; `sitecustomize.found = /usr/lib/python3.13/sitecustomize.py`,
  `status = "blocked by an empty stand-in"`; `PYTHONPATH`, `PYTHONHOME`,
  `PYTHONSTARTUP` null.
- Packages: all 13 pins at their pinned versions; `torch`, `mpi4py` absent.
- `parallel_map` (32 tasks, 4 workers): identical results, max relative
  difference 0.0. Matmul 2000 × 2000: 0.553 s (1 thread), 0.282 s (4 threads),
  speedup 1.96.
- In this Kaggle session the venv from the earlier run was reused (no venv
  creation lines); a fresh session goes through the `--without-pip` route,
  which worked in run `20261209T185957Z_check_env_seed0_1d7e72a`.

**Conclusion:** the Kaggle pipeline (fixed notebook → clean pinned venv → recorded
job → push) works; Phase 1 engineering is closed.

**Next step**
- Phase 2: verified URLs and SHA-256 in `src/data/celegans/sources.py`; loaders
  with the test-set lock (`results/prereg/unlock.json`); downloads through
  `kaggle/jobs.toml`; SESOI and analytic power from training animals only.

---

## Phase 2 — Data acquisition, loaders, layers, subsets, SESOI and power; job (a) prepared (2026-12-09 to 2026-12-10)

**Preregistration reference.** `prereg-v1` is a **lightweight** git tag pointing to
commit `76a2364e7053e1356417f1ce89875eab8732dac9`; the file is never edited.
Deviations and clarifications: `notes/deviations.md` (D1–D9); engineering
choices: `notes/decisions.md`. No WT test response and no *unc-31* data were read
(the *unc-31* archive is downloaded and checksummed only; test animals are locked
in code, `src/data/celegans/lock.py`). No model of ours has been fitted.

**Done (commands; all with `python scripts/run_job.py -- …`, code commit in the run id)**
- Step 2, downloads with checksums: `scripts/download_data.py --seed 0`
  (run `20261209T193128Z_download_data_seed0_27354fe`); sources and SHA-256 in
  `src/data/celegans/sources.py`; dataset table in `data/README.md`.
- Released-model check: `scripts/phase2/check_released_models.py --seed 0`
  (run `20261209T194333Z_check_released_models_seed0_35639bf`) → D4.
- Step 3, data checks: `scripts/phase2/data_checks.py --seed 0`
  (run `20261210T194055Z_data_checks_seed0_356c0ea`) → D5.
- Step 4, layers and shuffles (S = 50 draws per null):
  `scripts/phase2/build_layers.py --seed 0`
  (run `20261210T194440Z_build_layers_seed0_24e2dda`) → D6.
- Step 5, subsets: `scripts/phase2/subsets.py --seed 0`
  (run `20261210T195021Z_subsets_seed0_f7824d3`) → D8;
  SESOI and analytic power: `scripts/phase2/sesoi_power.py --seed 0`
  (run `20261210T195032Z_sesoi_power_seed0_f7824d3`) → D7, D9.
- Job (a) prepared: `src/models/lgssm_fast.py`, `tests/test_lgssm_fast.py`,
  `scripts/phase2/bench_estep.py`, `kaggle/jobs.toml`; local recorded run
  `20261210T202832Z_bench_estep_seed0_4c1fcce`
  (`scripts/phase2/bench_estep.py --seed 0 --iters 2 --stages equivalence,original,original_single,fast_cpu`) (stages equivalence, original_single, fast_cpu; no GPU, no mpiexec here).
- Unit tests: 38 passed (`pytest -q`).

**Results**
- *Recordings:* Randi WT export 113 recordings, Creamer's copy 110 (the paper:
  113 WT animals). Only in the export: pumpprobe_20210830_161543,
  pumpprobe_20210917_132736, pumpprobe_20211008_115929. Creamer's
  `create_data_set.py` has no exclusion list (it takes every recording in its
  source folder), so the three were absent from his source folder; the reason is
  not documented. We use Creamer's 110 (same data and split as the baseline).
  *unc-31*: 18 animals (paper; D3).
- *Neuron set:* 155 neurons from the 80 training animals (released models: 154;
  D4). Coverage: connectome edge 125, EleganSign 155, peptide gene 151, peptide
  receptor 151, monoamine release 12 (Pereira) / 17 (Wang), monoamine receptor
  145, CeNGEN 155.
- *Layers (model set):* mask 2,173 entries incl. diagonal (chemical 1,602,
  directed gap 632); 418 sign-constrained chemical edges (284 +, 134 −).
  Peptide short 86 gains / 8,705 entries (density 0.365); mid = long 88 / 12,073
  (0.506) (D6); monoamine 14 / 787 (0.033); Wang reading 14 / 1,208 (0.051).
  Free parameters: M0/M1 9,458; M2s 9,544; M2m/M2l 9,546; M3 9,558; MA1 9,472;
  M3w 9,558. Shuffle acceptance (±5% density): peptides 1.0, monoamine 0.052,
  Wang 0.036.
- *Published networks rebuilt exactly:* peptide per-couple sums = aggregates;
  monoamine aggregate exact with AIM/RIH/VC4/VC5 excluded from serotonin release
  (D5). Monoamine density: file 0.0315 (2,866 / 302·301) vs paper 0.0236
  (≈ 2,145 edges): unexplained; no monoamine subset gives 0.0236; the paper's
  peptide densities match the authors' later 01022024 files (D5).
- *EleganSign:* 4 pairs differ between S1 and S5 (ADFR→AIYR, ALNR→ADER,
  IL2L→ADEL, IL2R→ADER: S1 "+", S5 "complex"/"no pred"); S1 kept (decisions.md).
- *Subsets (frozen, `results/prereg/subsets.json`, SHA-256 35356851…):* ALL 9,987
  pairs, NOWIRE 5,603 (exploratory NODIRECT 9,092, NOWIRE3 3,639); events per
  ALL pair median 3 (17.5% single-event pairs).
- *SESOI (`results/prereg/sesoi.json`, SHA-256 ed150d50…):* r_rep_train ALL 0.2325,
  NOWIRE 0.2144 → SESOI P1 0.0233, P2 = P3 0.0214, P4 0.10.
- *Analytic power (`results/prereg/power.json`, SHA-256 03b7f5f6…):* MDE P1 0.096,
  P2/P3 0.113 (S = 20 and 50 almost equal: SD_boot dominates) = 4.1× and 5.3×
  SESOI; analytic power at the SESOI 0.07 (P1) and 0.05 (P2, P3). **P1–P3 are
  analytically underpowered** (pre-agreed rule: options (a) k-fold CV or (b)
  accept, to the user before any fit). P4: no analytic MDE (needs *unc-31*).
- *Job (a):* no steady-state filter (missing-value pattern changes at almost every
  step; decisions.md). Exact batched E-step passes the equivalence rule on real
  data (largest relative LL difference ~1e-15, parameters ≤ ~6e-12).
  Timing in this development container (4 cores, 15 GB; not Kaggle): seconds per
  EM iteration on the 80 training animals — unmodified Creamer `em_step`, one
  process, 4 BLAS threads, 1,606 s (measured on 8 animals, 2 iterations,
  extrapolated by time points); our batched E-step on CPU 318 s (second
  iteration; first 352 s including the input-moment cache), 5.0× faster, peak RSS
  6.4 GB. MPI-4 original and GPU not measured here (no mpiexec, no GPU).
  Preregistered plan (Section 8) in EM iterations: M0 200; real + null fits
  (7 + 8·S)·K; simulations R_total·(3 + 20)·K. At K = 200 with the measured CPU
  speed: M0 18 h; S = 20 fits 2,952 h; S = 50 7,195 h; R = 20+20 16,264 h;
  R = 50+50 40,659 h (K = 50: one quarter of the fit and simulation hours).

**Open questions (need the user before any fit)**
1. Power: P1–P3 analytically underpowered → (a) k-fold CV or (b) accept.
2. Compute: the preregistered plan (Section 8) is far beyond a Kaggle budget even
   with the fast E-step; by the preregistered rule, work stops before changing
   S, K, R, the model list or the design.
3. Job (a) on Kaggle (GPU P100) to replace the GPU estimate and time the
   original code with MPI.

**Next step:** user merges this branch to `main` and runs the fixed Kaggle
notebook once with accelerator **GPU P100** (job (a) in `kaggle/jobs.toml`); then
decisions on power and compute.

---

## Phase 2 close-out — v1 stop rule triggered; v2 drafted; alternative route assessed (2026-12-10)

**Decision (user): the preregistered v1 design is NOT run.** Outcome of the stop
rules of `notes/preregistration.md` Section 6 (underpowered: MDE > 2 × SESOI) and
Section 8 (compute: S = 20 infeasible → stop and report). Full record with the
power and compute tables: `notes/decisions.md`, "Outcome of the preregistered stop
rule". **No model of ours fitted; no WT test response and no *unc-31* data read;
test set and *unc-31* stay locked.**

**Power (v1, `results/prereg/power.json`, training animals only)**

| Test | SESOI | MDE (S = 20) | MDE (S = 50) | MDE / SESOI | Power at SESOI |
|---|---|---|---|---|---|
| P1 (ALL) | 0.0233 | 0.096 | 0.096 | 4.1 | 0.07 |
| P2, P3 (NOWIRE) | 0.0214 | 0.113 | 0.113 | 5.3 | 0.05 |

**Compute (CPU benchmark, 318 s per EM iteration):** K = 200, S = 20,
R = 20 + 20 → ≈ 19,231 h (1,673 sessions of 11.5 h); K = 50 → ≈ 4,821 h; ~84% of
it is the simulated controls. Kaggle GPU and MPI timings pending (job (a)).

**Done**
- Job (a) is ready on `main` (`kaggle/jobs.toml`: `scripts/phase2/bench_estep.py
  --seed 0 --iters 2`; downloads `creamer2025_data`, `creamer2025_code`;
  `install_mpi = true`; `extra_pip = ["torch"]`), unchanged since commit 14c27f7
  (merged in PR https://github.com/omidiz/worm-multilayer-connectome/pull/7).
- `notes/prereg_v2_draft.md`: preregistration v2 **proposal, not frozen**
  (written after seeing the training-data-only power and compute analyses):
  primary estimand = held-out one-step-ahead predictive log-likelihood (observed
  entries, nats per observed value, paired animal bootstrap vs shuffled layers);
  model set M0, M1, M2s, M3 with S = 20 shuffles each; SESOI_LL = 0.1 × gain of
  the real wiring over a shuffled wiring (training animals); fixed K; cheapest
  controls (leave-one-shuffle-out negative control, 10-replicate planted-layer
  positive control); stage-B Kaggle pilot to estimate power; decision rule if
  still underpowered.
- New code (our own): `src/evaluation/predictive_ll.py` (exact observed-entry
  predictive LL from Creamer's filter recursion), `tests/test_predictive_ll.py`,
  `scripts/phase2/v2_power_released.py`.
- Stage A planning analysis (exploratory for v2; training animals only; released
  models, in sample (D4); no fit).

**Results (stage A, run `20261210T211709Z_v2_power_released_seed0_1f9edca`)**
- 80 training animals on the released 154 neurons; 11,855,851 observed values after
  a 60-sample burn-in. Mean ℓ (nats per observed value): connectome-constrained
  0.64697, shuffled mask 0.64409, fully connected 0.67635.
- Wiring contrast (constrained − shuffled mask): mean 0.00287, SD over animals
  0.00556, positive in 80% of animals, mean / SD 0.52, SD_boot (30 animals)
  0.00100, MDE 0.0031. Fully connected − constrained: mean 0.0294, SD 0.0718.
- Provisional SESOI_LL = 0.000287. Power at SESOI: 0.025 (noise as wiring
  contrast), 0.013 (noise as dense contrast), 0.73 (noise proportional to effect):
  **stage A cannot show v2 is adequately powered**; stage B (fitted layers) needed.
- Released fits' convergence: 99% of the 200-iteration LL gain at iterations 80–93,
  99.9% at 159–169; last 10 iterations still gain 4.0–6.1 × 10⁻⁴ per observed value
  (> provisional SESOI_LL) → v2 uses a fixed K, not a tolerance rule.
- Unit tests: 37 passed, 2 skipped (`pytest -q`; the 2 need Ripoll-Sánchez data, not downloaded in this container).

**Alternative route (spontaneous NeuroPAL whole-brain data), metadata only**
(sources read 2026-12-10: wormwideweb.org/about/datasets, Zenodo records 8185377,
19388374, 19414639, 7830052, WormWideWeb-data manifests on GitHub; publisher pages
for all three papers blocked: www.sciencedirect.com HTTP 403, www.nature.com login
redirect, pubmed.ncbi.nlm.nih.gov browser check):
- Atanas et al. 2023: 68 datasets (one animal each; 40 with NeuroPAL labels;
  types: baseline 14 + 21 NeuroPAL, heat 11 + 19 NeuroPAL, gfp 3), freely moving,
  processed HDF5 traces (568.8 MB bundle) + label files, Zenodo v2 licence CC BY 3.0
  US (current v4 page shows no licence).
- Dag et al. 2023: 15 datasets (8 NeuroPAL), food-patch / re-feeding events,
  processed HDF5 (74.6 MB); no licence on the data record (code record MIT).
- Kramer et al. 2026: no data location, animal numbers or licence could be
  verified (article behind a login).
- Not verified for any: recording length, volume rate, neurons per animal,
  genotypes (e.g. *tph-1*).

**Commands**
```bash
pytest -q
python scripts/run_job.py -- scripts/phase2/v2_power_released.py --seed 0
```

**Open questions (user)**
- v2 [DECIDE] items (H3 as LL-based secondary or dropped; SESOI source; evoked-window
  LL secondary or co-primary; K).
- v2 vs alternative route.

**Next step:** user merges this branch to `main` and runs job (a) on Kaggle with
GPU P100; then decide on the v2 draft and, if kept, write and run the stage-B pilot
on Kaggle.
