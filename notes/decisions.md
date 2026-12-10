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

- **2026-12-09 — All computation runs outside the Claude Code session (user decision).**
  Analyses, benchmarks and fits run on Kaggle Notebooks (4 CPU cores, optional
  GPU), or on the user's machine, a cluster or Colab, via `scripts/run_job.py`;
  `notebooks/kaggle_runner.ipynb` clones the repo, runs the listed jobs and pushes
  each `results/runs/<run_id>/` folder to GitHub when the job ends (also on failure
  or timeout). *Reason:* save Claude Code usage; long fits (Creamer et al.: ~40 h
  per fit on one desktop) cannot run in a cloud session anyway.
  *Details:* token from a Kaggle/Colab Secret `GITHUB_TOKEN` (fine-grained, this
  repo only, Contents read/write), passed to git as a one-command HTTP header, never
  stored in `.git/config` or printed; commits are authored by the repository
  owner; push retries with rebase (each run writes its own folder, so no
  conflicts); outputs > 50 MB stay in `large/` (gitignored), per the rule that
  large derived arrays are not committed. *Alternatives:* Kaggle's own "link to
  GitHub" only saves the notebook file, it cannot push outputs; Kaggle Datasets
  for results would be outside the repository.

- **2026-12-09 — Parallelism: BLAS threads or process pool, never both; GPU optional.**
  Replaces the Phase 0 rule "CPU only". `src/compute.py` detects the usable cores
  (affinity mask and container cgroup quota; `os.cpu_count()` can report host
  cores), sizes BLAS to all of them for single-process work, and runs independent
  tasks with one spawned worker per core and 1 BLAS thread each (avoids
  oversubscription). Seeds for parallel tasks come from `SeedSequence.spawn`, so
  results do not depend on the number of workers (tested). Creamer et al.'s code
  (commit bba43302d50a) is numpy + mpi4py, parallel over animals, no GPU: it is run
  with `run_job.py --mpi <cores>` (Open MPI root flags set for Kaggle/Colab). A GPU
  is used only for code we write where a benchmark shows a gain and CPU results
  match. *Reason:* user asked to use all 4 cores and the GPU when useful; a GPU
  requirement would break CPU-only runs and the reproduction.

- **2026-12-09 — Resumable long jobs.**
  Kaggle sessions end after at most 12 h. `run_job.py` sets a deadline
  (`WORM_DEADLINE_UNIX`); long scripts save atomic checkpoints (`src/checkpoint.py`)
  and exit with code 75 before it; the runner also stops the job at the budget.
  *Open (Phase 4):* where checkpoints persist between Kaggle sessions (attached
  earlier notebook output, a separate git branch for small checkpoints, or the
  user's own storage), decided once checkpoint sizes are known.

- **2026-12-09 — threadpoolctl 3.8.0 added to requirements.**
  Resizes BLAS pools in worker processes and records the BLAS library in run
  manifests. Requires Python >= 3.10, compatible with the Python >= 3.11 rule.

### Preregistration v0.2 decisions (2026-12-09, before any data download or fit)

- **NOWIRE = no wired path of length ≤ 2 (user decision).**
  Defined on Creamer's own connectome (four NemaNode files, `comb_style='or'`,
  read from their `load_anatomical_data`), chemical synapses directed, gap
  junctions undirected and counted as wired. *Reason:* the literal "no path at
  all" subset is expected to be almost empty; length ≤ 2 removes direct and
  one-relay wired explanations while keeping enough pairs. Lengths 1 (NODIRECT)
  and 3 are exploratory sensitivity analyses only (NODIRECT was a secondary
  subset in v0.1).

- **Wireless layers: one gain per couple, binary couple matrices (user decision on
  the gain; binary chosen by us).**
  `A = W + Σ_c g_c M_c`, one gain per peptide–receptor couple (92 in
  Ripoll-Sánchez 2023) and per monoamine–receptor couple (14). *Reason (user):* a
  free weight per wireless edge adds thousands of parameters for dense peptide
  layers (short range density 0.34), which makes overfitting likely and makes the
  model nearly fully connected. *Binary vs expression-scaled — binary, because:*
  (1) the Ripoll-Sánchez networks are binary per couple at a fixed CeNGEN
  threshold, so the summed layer is exactly the published network; (2) CeNGEN
  expression values are not comparable across genes (gene-specific detection,
  values spanning orders of magnitude), so scaling would let a few highly detected
  genes dominate; (3) mRNA level is a weak proxy for peptide release or receptor
  protein; (4) the per-couple gain already absorbs each couple's overall strength.
  Expression scaling is exploratory. *Restriction to pairs outside the wired mask:*
  on wired pairs the free `W` entry absorbs the wireless term, so `g_c` would not be
  identifiable.

- **Shuffled wireless layers by neuron-label permutation of expression matrices.**
  Peptide-expression and receptor-expression matrices (neurons × genes) are
  permuted independently over neurons; couple matrices are rebuilt with the real
  range restriction and wired-pair exclusion; draws are accepted within ±5% of the
  real layer's density. *Reason:* the user asked that shuffles use exactly the same
  parameterization and keep counts and degrees as far as possible; permuting whole
  neuron rows keeps each gene's count and each neuron's co-expression, which a
  gene-by-gene permutation would destroy. Exact degree preservation is impossible
  in this parameterization (degrees follow from expression and anatomy), so
  density is matched and the degree correlation is reported.

- **Does the gain parameterization reduce fit time? Mostly no.**
  EM time per iteration is dominated by the E-step (Kalman smoothing over all
  time points and animals, cubic in the number of neurons), which does not depend
  on how many parameters are free. The joint M-step with gains is a small extra
  cost (Schur complement or bounded least squares). Possible indirect saving:
  fewer parameters may need fewer EM iterations, but K is fixed for all models,
  so this is not used. Measured in the Phase 4 benchmark.

- **Primary test = paired hierarchical bootstrap of E = real − mean(shuffles)
  (user decision).**
  *Reason:* a rank-based permutation test over S shuffles cannot go below
  p = 1/(S+1) (S = 10 → 0.091; S = 20 → 0.048), so it cannot reach Holm-adjusted
  significance. The bootstrap over held-out animals and shuffle draws captures both
  animal sampling noise and shuffle-draw variance. The z-score and the permutation
  p-value are reported descriptively. S is fixed after the Phase 4 benchmark,
  before any test evaluation, target ≥ 50; we propose a minimum of 20 (with fewer,
  the mean of shuffles is too noisy) — to be confirmed by the user.

- **Warm-start from M0 with identical initialization and fixed K (user decision).**
  All augmented models start from the same fitted M0 (gains 0); real and shuffled
  wireless models with the same sign constraints start from identical parameters.
  K is fixed from the compute budget, not tuned on data. *Reason:* removes any
  advantage from initialization or iteration count; avoiding data-driven K
  removes a model-selection step that would otherwise need an inner split.

- **SESOI fixed, measured within training animals; TOST with three outcomes.**
  SESOI = 10% of reproducibility (P1–P3), 0.10 for P4 (user decision), never
  changed after seeing data. We measure reproducibility within the 80 training
  animals (50 vs 30 animal splits) rather than train vs test, so that no test
  response is read before unlock — to be confirmed by the user. Outcomes: helps /
  does not help by more than the SESOI (TOST) / inconclusive, applied in that
  order; "hurts" and "equivalent within ±SESOI" are sub-labels of outcome 2.

- **Simulated positive and negative controls (user decision), labelled "pipeline
  validation, not a result".**
  Simulator = Creamer's released connectome-constrained model (trained on the same
  80 training animals); planted short-range peptide layer of SESOI size (positive)
  or none (negative); same pipeline, statistics and decision rules. The positive
  recovery rate is the empirical power. *Shortcut (stated):* the simulated M0 is
  warm-started from the simulator's wired parameters rather than fully refitted,
  because a full 200-step fit per replicate (~10–40 h) is not affordable.

- **Monoamine layer: Ripoll-Sánchez 2023 primary, Wang 2024 + CeNGEN secondary
  (user decision).**
  The Ripoll-Sánchez monoamine network is published, but only as an aggregate
  matrix (GitHub `LidiaRipollSanchez/Neuropeptide-Connectome`, commit
  6689619236ba1b4681a9a77b3d918d513416336c, MIT licence; not in the figshare
  collection). Per-couple matrices are rebuilt from the couple list and the CeNGEN
  threshold-4 receptor expression in the same repository and accepted only if they
  sum exactly to the aggregate. Their monoamine source neurons come from Pereira et
  al. 2015, not from Wang et al. 2024, so the Wang-based secondary layer (synthesis
  or uptake, same couples, same receptor expression) tests the updated atlas.
  *To check in Phase 2:* the aggregate file has 2,881 non-zero entries of
  302 × 302 (off-diagonal density 0.0315), while the paper reports a monoamine
  density of 0.0236; the definition behind the paper's number must be found
  before use.

- **Synaptic sign from Fenyves et al. 2020 (EleganSign), not our own rule (user
  decision).**
  S1 Data (NT+R predictions, WormWiring connectome), S5 Data for alternative
  reconstructions. Sign is applied per (pre, post) neuron pair to Creamer's
  chemical edges; pairs with a gap junction, "complex", "unpredicted" or missing
  predictions stay unconstrained. *Reason:* a published, peer-reviewed rule;
  building our own receptor list would add researcher degrees of freedom. This
  replaces the v0.1 rule (Wang 2024 + CeNGEN, own gene lists).

- **unc-31 responses and UNCDIFF locked until all fits finish.**
  Phase 2 downloads and checksums the *unc-31* archive and reads only metadata;
  UNCDIFF is computed at unlock by the frozen script. Loaders enforce this with an
  unlock file. *Reason:* the user asked that *unc-31* data stay locked; v0.1 would
  have read *unc-31* responses to define UNCDIFF before fitting.

- **No redistribution of OSF / figshare / supplementary raw data (user decision).**
  Only download scripts with checksums and derived results are published.
  Ripoll-Sánchez's figshare items carry no licence field; the GitHub repository is
  MIT; OSF projects have no licence.

### Preregistration v1 amendments (2026-12-09, user-approved; frozen as `prereg-v1`)

- **Shuffle order of operations: permute labels → range mask → remove wired pairs
  → density check (user amendment).** *Reason:* the density that must match is
  the density of what actually enters the model; checking before the range mask
  or the wired-pair removal would match the wrong quantity. *Feasibility
  (checked before freezing, static layers only):* all 92 published
  Ripoll-Sánchez couple networks are binary peptide × receptor outer products,
  and the short- and mid-range versions equal them times the anatomical mask
  rebuilt from the authors' table and MATLAB code, exactly; aggregates equal the
  sums (`results/prereg/ripoll_rebuild_check.json`). The published short-range
  aggregate has off-diagonal density 0.3444 (0.3451 with the diagonal), close to
  but not exactly the paper's 0.3437; the paper's exact definition is unknown and
  irrelevant to the model, which uses the matrices.
- **UNCDIFF: ≥ 3 events from ≥ 2 animals per strain; event-level permutation; left
  and right neurons separate.** *Reason:* ≥ 2 animals keeps one animal from
  defining a pair's difference; an animal-level permutation would have too few
  relabelings (e.g. 6 for 2 + 2 animals, minimum p = 1/3) to select any pair.
  The event-level test is liberal, which is acceptable because it only selects
  target pairs; the confirmatory test is the animal bootstrap. Left/right are kept
  separate because the atlas and Creamer's model identify them separately.
- **H3 nested gain G = c(M3).** *Reason:* the parent without wireless layers
  predicts zero change, so its correlation with the observed change is defined as
  0; this lets H3 use exactly the H1 decision rules as requested.
- **ALLBOTH as a secondary H3 target (user amendment: "UNCDIFF and all pairs").**
  Kept secondary (BH family) so the primary Holm family stays at four tests.
- **Simulation shortcut optimism:** 3–5 full-refit replicates per control if
  affordable; otherwise power is reported as an upper bound (user amendment).
- **Minimum S = 20; stop and report if infeasible** (user amendment).

- **2026-12-09 — parallel_map runs every task with a fixed BLAS thread count
  (default 1), also in serial mode.**
  *Reason:* the first Kaggle check (`results/runs/20261209T183657Z_check_env_seed0_a0c0a40`)
  found serial and parallel results not bitwise identical: serial tasks ran with
  4 BLAS threads, workers with 1, and OpenBLAS sums in a different order with
  different thread counts. With a fixed thread count per task, results are
  bitwise identical whatever the number of workers (tested). Single-process jobs
  are bitwise reproducible only with the same BLAS library and thread count; both
  are recorded in every `run.json`.

- **2026-12-09 — Kaggle/Colab runner installs the pins into a clean venv
  (`/tmp/worm-venv`).**
  *Reason:* installing the pins into Kaggle's Python downgraded/upgraded packages
  that Kaggle's own tools depend on (pip reported conflicts, e.g. ydata-profiling,
  numba, tensorflow) and left unpinned packages from the image visible to jobs. A
  clean venv gives every job exactly the pinned set. Fallback to the platform
  Python if a venv cannot be created. A GPU job will need PyTorch pinned and
  installed in the venv (decided when such a job exists).

- **2026-12-09 — Fixed Kaggle notebook; jobs defined in the repository (user decision).**
  The Kaggle notebook has two cells that never change: pull the latest `main`,
  then run `scripts/remote_runner.py`, which reads `kaggle/jobs.toml`. All logic
  (venv, install, downloads, jobs, push) lives in the repository, so the notebook
  never has to be re-imported. *Alternative not taken:* GitHub Actions pushing
  the notebook through the Kaggle API on every change (automatic runs) — needs a
  Kaggle API token stored in GitHub and starts Kaggle runs without the user;
  can be added later if wanted.

- **2026-12-09 — Clean venv without ensurepip; no silent fallback to the platform
  Python.**
  *Observation:* in the second Kaggle run
  (`results/runs/20261209T185051Z_check_env_seed0_dcb5489`) `python -m venv`
  failed because Kaggle's Python has no `ensurepip`; the runner fell back to the
  platform Python and installed the pins there (visible in `run.json`: `torch`,
  which is not in `requirements.txt`, was importable). That is what the clean-venv
  decision above was meant to avoid. *Change:* if `python -m venv` fails, the
  runner creates the venv with `--without-pip` and lets the platform's pip install
  pip into it (`pip --python <venv python>`, pip >= 22.3); if that fails too, the
  runner stops before any job, unless `kaggle/jobs.toml` sets
  `allow_platform_python = true`. Every `run.json` now records `python_env`
  (interpreter, `sys.prefix`, whether it ran in a venv), and `summary.md` shows
  it. *Reason:* the exact package set of every result must be known; a silent
  fallback hides that. *Alternatives:* `virtualenv` or `uv` (extra download, extra
  tool); always using the platform Python (conflicts with Kaggle's packages).

- **2026-12-09 — Venv commands run without the platform's PYTHONPATH,
  PYTHONHOME, PYTHONSTARTUP; run.json records the start-up `sitecustomize`.**
  *Observation:* on Kaggle the venv Python imported the platform's
  `sitecustomize.py` (failing on `import wrapt`) for every command
  (`results/runs/20261209T185957Z_check_env_seed0_1d7e72a`). *Reason:* platform
  code should not run inside the pinned environment; our scripts add the
  repository root to `sys.path` themselves, so they do not need `PYTHONPATH`.
  The platform Python (venv creation, pip bootstrap) keeps its environment
  unchanged. *Not done yet:* shadowing a `sitecustomize.py` located in the base
  Python's library folder (a venv still reads that folder); decided only if the
  next Kaggle run shows that this is the source.

- **2026-12-09 — The platform `sitecustomize.py` is blocked in the venv by a
  `.pth` stand-in.**
  *Observation:* Kaggle's file is `/usr/lib/python3.13/sitecustomize.py`
  (`results/runs/20261209T190356Z_check_env_seed0_c0ae175`), in the base
  library folder that every venv reads, so removing `PYTHONPATH` was not enough.
  *Change:* `worm_no_platform_sitecustomize.pth` in the venv's site-packages
  registers an empty `sitecustomize` module; Python processes `.pth` files
  before it imports `sitecustomize`, so the platform file never runs. Recorded
  per run in `run.json` (`python_env.sitecustomize`). *Reason:* jobs should run
  only our pinned code; the platform's start-up hooks (Kaggle integrations) are
  not needed. *Alternatives:* install `wrapt` so the hook runs fully (more
  platform code in the job, the opposite of the goal); a separate interpreter
  such as a standalone Python downloaded by `uv` (an extra tool and download);
  `python -S` (also disables the venv's own site-packages).

### Phase 2 (2026-12-09)

- **2026-12-09 — Phase 2 data work runs in the Claude Code session (user
  decision).** Downloads, loaders, data checks, layer building, subsets, SESOI
  and the analytic power analysis run here, each through `scripts/run_job.py`
  with a fixed seed (so command, commit, packages and output checksums are
  recorded in `results/runs/<run_id>/`). *Reason:* these steps are light (< 1 GB
  of downloads, minutes of CPU) and need quick iteration on name mismatches and
  data surprises; one Kaggle round trip per fix would be slow. This is an
  exception to the CLAUDE.md rule "every analysis runs elsewhere"; fits,
  benchmarks and simulations still run on Kaggle (or the user's machine).
  Only results, reports and small JSON files are committed; raw data stay in
  `data/` (gitignored) and are re-downloadable with `scripts/download_data.py`.
- **2026-12-09 — Deviations and clarifications of the frozen preregistration go
  to `notes/deviations.md`** (timestamp, type, reason, data seen). Engineering
  changes that leave every preregistered analysis unchanged stay in this file.
- **2026-12-09 — Creamer's preprocessed recordings are converted with his own,
  commented-out preprocessing step.** The OSF qxhjd archive holds raw traces per
  recording (`neural_data.txt`, `nan_mask.txt`, `cell_ids.txt`, stimulation
  files); Creamer's `load_data` expects `funcon_preprocessed_data.pkl`, whose
  creation is commented out in `create_data_set.py` (commit bba43302d50a). We
  apply exactly that step (`loading_utilities.preprocess_data`, start index 120,
  photobleach correction, filter size 2, stimulation codes −1/−2/−3 dropped) by
  importing his unmodified module (`src/data/celegans/creamer.py`). *Reason:*
  same preprocessing as the paper without editing third-party code.
  *Alternative:* re-implementing the step (risk of silent differences).
- **2026-12-09 — No released Creamer model is used as warm start M0.** Checked
  as the user asked (`scripts/phase2/check_released_models.py`, run
  `20261209T194333Z_check_released_models_seed0_35639bf`): the released models
  have 154 neurons, our exact training neuron set has 155, 7 neurons differ, and
  no 80/30 split of the 110 OSF recordings reproduces the released set. They were
  not fitted on our 80 training animals, so a warm start from them would carry
  information from unknown animals (possibly our test animals). M0 is fitted from
  Creamer's initialization on our training animals (200 EM steps); job (a)
  estimates its cost. The released models are read only for the Section 7
  evaluation-code check and the 6a sensitivity analysis. Effects on preregistered
  rules: deviation D4 in `notes/deviations.md`. The Phase 4 check "M0 reproduces
  Creamer's reported training-set behaviour" therefore applies to our own M0
  (training log-likelihood trajectory and Section 7 numbers), not to a released
  model.
- **2026-12-10 — One neuron-name standard: Creamer et al.'s.** Upper case,
  motor-neuron numbers without zero padding (AS1, VC4); `DB1/3` → DB1 and
  `DB3/1` → DB3 (Pereira Table 2, both cholinergic, so no layer depends on it);
  labels with "?" or class-level labels count as unidentified
  (`src/data/celegans/names.py`). *Reason:* the model's neuron set and its data
  come from Creamer's files; every other source is converted to it.
- **2026-12-10 — EleganSign: pairs present in S1 and S5 keep the S1
  prediction.** Four pairs differ between S1 (WormWiring) and S5 (Varshney):
  ADFR→AIYR, ALNR→ADER, IL2L→ADEL, IL2R→ADER (S1 "+", S5 "complex" / "no pred").
  The preregistration uses S5 only for pairs absent from S1; among S5 sheets,
  Cook 2019 is used before Varshney 2011 (more recent reconstruction).
- **2026-12-10 — The peptide couple order is confirmed against CeNGEN gene
  ids.** For the 77 of 92 couples whose gene names map to WormBase ids in the
  cengen.org table, the peptide and receptor vectors recovered from the figshare
  long-range matrices equal the authors' CeNGEN threshold-4 rows exactly; the
  other 15 use gene names not present in that table (renamed or newer genes).
  So figshare network *k* = row *k* of the 500 nM couple list.
- **2026-12-10 — The Beets et al. 2023 machine-readable couple table is not
  downloaded.** The journal supplement on `www.cell.com` returns HTTP 403 from
  this environment; the author-manuscript supplement (Europe PMC) holds Table S1
  (PDF) and Data S1 (trees, sequences) only. Nothing preregistered depends on it
  (the couples are Ripoll-Sánchez's 92, derived from Beets 2023).
- **2026-12-10 — Shuffle random streams: preregistered seed plus a fixed layer
  key.** Draw *s* of a null layer uses
  `SeedSequence(1000 + s, spawn_key=(key,))` with key 1 = peptide (all ranges),
  2 = monoamine (Pereira), 3 = monoamine (Wang, M3w), 4 = signs
  (`src/network/shuffles.py`). *Reason:* with the plain seed 1000 + s, the
  shuffled peptide and monoamine layers combined in M3-shufW would share one
  permutation stream (identical first permutations of the same neuron set).
  Rejected draws continue the same stream, so every accepted draw is a
  deterministic function of (s, key).
- **2026-12-10 — Shuffle acceptance (S = 50 draws per null layer,
  run `20261210T194440Z_build_layers_seed0_24e2dda`).** Peptide layers: every
  first permutation is accepted (density ratio 0.96–1.04). Monoamine layers:
  acceptance 0.052 (Pereira) and 0.036 (Wang), at most 74 and 185 attempts; the
  accepted draws have 0.6–5% **more** entries than the real layer (permuted
  senders overlap wired pairs less often than the real senders), within the
  preregistered ±5%. No couple is empty in any draw. In/out-degree correlation
  with the real layer: short-range peptides 0.21 / 0.56, other layers ≈ 0.
- **2026-12-10 — Real layer arrays are not committed.** `layers_real.npz` stays
  in the run's `large/` folder; every script rebuilds the layers
  deterministically from the downloaded data (`src/data/celegans/layers.py`).
- **2026-12-10 — Job (a): no steady-state (converged-gain) Kalman filter.**
  A steady-state filter reuses the gain once the covariance recursion has
  converged, which needs long runs of time steps with the same missing-value
  pattern. In the 80 training animals (missing-value masks only, after Creamer's
  preprocessing) the pattern changes at almost every step: median 3,219 changes
  per animal for a median length of 3,220.5 steps; per step, a median of 12
  neurons switch between recorded and missing (10% / 90% quantiles 6 / 20). A
  median of 89.5 of the 155 neurons are never recorded in an animal; the
  remaining ones are tracked with frequent gaps. The gain therefore never
  converges and a steady-state filter would reuse it at no step (no speed-up
  even if exact). Not implemented; the exact optimisations below are used
  instead.
- **2026-12-10 — Job (a): exact batched E-step in our own module.**
  `src/models/lgssm_fast.py` (our code; Creamer's code is unmodified) computes
  the same filter/smoother as Creamer's `lgssm_filter` / `lgssm_smoother`, for
  Creamer's configuration only (one dynamics lag, C = I, D = 0, diagonal R;
  checked at run time): (1) covariance form with one Cholesky factorisation of
  `P_t + R_t` per step instead of five inversions/solves (algebraically equal to
  Creamer's information form; missing entries get variance 1e8 exactly as in his
  code); (2) animals batched (sorted by length, padded) in PyTorch, float64, on
  GPU if present, else CPU; (3) the lagged-input moment `Mu1` (6930 × 6930), which
  does not change across EM iterations, is computed once from sparse lagged
  inputs (integer counts for 0/1 inputs, so the sum is exact). The M-step is
  Creamer's own `em_step` code, called through a subclass (`make_fast_class`).
  **Equivalence rule (stated before the real-data run):** an implementation is used
  only if, over 3 EM iterations from Creamer's initialisation on 3 real training
  animals, every log-likelihood agrees with the unmodified code within relative
  1e-8, and every parameter (A, B, Q, R, emission offsets, initial means and
  covariances) within 1e-6 × max(1, max|θ|). The same check on tiny synthetic
  problems is a unit test (`tests/test_lgssm_fast.py`). Float64 only: Kaggle's
  P100 GPU (not the T4, whose float64 rate is 1/32 of float32) is the GPU to use.
- **2026-12-10 — Job (a): the original code is timed on 8 animals and
  extrapolated.** Creamer's `em_step` keeps one 6930 × 6930 float64 input moment
  per animal until the gather (0.38 GB each; 80 animals ≈ 31 GB, computed from the
  array sizes, not measured), which exceeds the RAM of a Kaggle session, so the
  4-rank MPI timing uses 8 training animals at evenly spaced length quantiles and
  scales seconds per iteration by total time points (E-step linear in T; the
  M-step's share is small and not scaled separately — stated as an approximation).
  Our implementation is timed on all 80 animals.
- **2026-12-10 — Runner options `install_mpi` and `extra_pip`.**
  `kaggle/jobs.toml` can install Open MPI + mpi4py without launching the job
  under mpiexec (the benchmark launches its own 4-rank subprocess for the
  original code), and install unpinned extras such as PyTorch in the clean venv
  for one session (the venv hides the platform's PyTorch; PyTorch stays unpinned,
  CLAUDE.md; its version is recorded in each run's `run.json`).
- **2026-12-10 — Job (a): local pre-check of the equivalence stage (passed).**
  `python scripts/phase2/bench_estep.py --seed 0 --stages equivalence` run in this
  development container (CPU, PyTorch CPU build; not a recorded run — the Kaggle
  job repeats it): 3 training animals (pumpprobe_20221010_173036,
  pumpprobe_20230215_150553, pumpprobe_20230228_151210; T = 709, 1677, 2934),
  3 EM iterations from Creamer's initialisation. Largest relative log-likelihood
  difference 1.3e-15; largest scaled parameter difference 5.7e-12 (input
  weights), A 1.3e-13, Q 1.6e-13, R 2.2e-13, offsets / initial means /
  initial covariances ≤ 5.5e-15 — far inside the stated tolerances (1e-8, 1e-6).
- **2026-12-10 — Job (a): local recorded benchmark (CPU only).** Run
  `20261210T202832Z_bench_estep_seed0_4c1fcce` in this development container
  (4 cores): equivalence passed (as in the pre-check); unmodified `em_step` in one
  process 1,606 s per EM iteration on 80 animals (extrapolated from 8); batched
  E-step on CPU 318 s (5.0×). The Kaggle job adds the 4-rank MPI timing of the
  original code and the GPU timing. The first attempt of the 80-animal CPU run
  ran out of memory because returned arrays were NumPy views of a batch's whole
  covariance storage; fixed (copies, tested) before this run.

### Outcome of the preregistered stop rule (2026-12-10)

- **2026-12-10 — The preregistered v1 design is NOT run (user decision).**
  Outcome of the stop rules in `notes/preregistration.md` Section 6 ("Pre-agreed
  consequences": MDE > 2 × SESOI → underpowered, options put to the user before
  any real fit) and Section 8 ("If S = 20 does not fit, work stops and is reported
  to the user before anything is changed"). **No model of ours has been fitted;
  no WT test-animal response and no *unc-31* data have been read; the test set and
  *unc-31* stay locked** (`src/data/celegans/lock.py`, no `results/prereg/unlock.json`).
  *Reason (user):* P1–P3 are analytically underpowered (power ≈ 0.05–0.07 at the
  SESOI) and more shuffles do not help (the animal-bootstrap term dominates), so
  hundreds of GPU hours would almost certainly end in "inconclusive".
  *Evidence 1 — analytic power* (`results/prereg/power.json`, run
  `20261210T195032Z_sesoi_power_seed0_f7824d3`, training animals only, D7, D9;
  power at the SESOI = Φ(SESOI / σ − z₀.₉₈₇₅) with σ = MDE / 3.083, computed
  from that file):

  | Test | Subset | SESOI | SD_boot | SD_shuf | MDE (S = 20) | MDE (S = 50) | MDE / SESOI | Power at SESOI (S = 20) |
  |---|---|---|---|---|---|---|---|---|
  | P1 (H1) | ALL | 0.0233 | 0.0309 | 0.0187 | 0.096 | 0.096 | 4.1 | 0.07 |
  | P2 (H2a) | NOWIRE | 0.0214 | 0.0364 | 0.0244 | 0.113 | 0.113 | 5.3 | 0.05 |
  | P3 (H2b) | NOWIRE | 0.0214 | 0.0364 | 0.0244 | 0.113 | 0.113 | 5.3 | 0.05 |
  | P4 (H3) | UNCDIFF | 0.10 | — | — | not computable before unlock | | | |

  *Evidence 2 — compute* (run `20261210T202832Z_bench_estep_seed0_4c1fcce`,
  development container, 4 CPU cores; Kaggle GPU / MPI timings pending, job (a)):
  unmodified Creamer `em_step`, one process: 1,606 s per EM iteration (80 animals,
  extrapolated from 8); our exact batched E-step on CPU: 318 s (5.0×). Section 8
  plan: M0 200 iterations + K × (7 + 8 S) fits + R_total × (3 + 20) × K simulation
  iterations; at 318 s per iteration (11.5 h sessions):

  | K | S | R_total | M0 h | total h | 11.5-h sessions |
  |---|---|---|---|---|---|
  | 25 | 20 | 40 | 17.7 | 2,419 | 211 |
  | 50 | 20 | 40 | 17.7 | 4,821 | 420 |
  | 50 | 50 | 100 | 17.7 | 11,979 | 1,042 |
  | 100 | 20 | 40 | 17.7 | 9,624 | 837 |
  | 200 | 20 | 40 | 17.7 | 19,231 | 1,673 |
  | 200 | 50 | 100 | 17.7 | 47,865 | 4,163 |

  About 84% of the K = 200, S = 20, R = 20 + 20 total is the simulated controls.
  *Next:* a preregistration v2 is drafted (`notes/prereg_v2_draft.md`, NOT
  frozen), written after seeing these training-data-only power and compute
  analyses; job (a) on Kaggle GPU P100 gives the real GPU and MPI timings.
  *Alternatives considered:* (a) k-fold cross-validation over all 110 WT animals
  (k × the compute; by a rough 1/√n scaling, not computed by a script, the MDE
  would still exceed 2 × SESOI); (b) run v1 and report as underpowered (rejected:
  expected outcome "inconclusive" at very high cost).
