# CLAUDE.md — worm-multilayer-connectome

## Project goal

Build a whole-brain **multilayer dynamical model of *C. elegans*** that combines
the known communication layers, and **quantify how much each layer contributes to
explaining measured neural activity**, inside the same model framework as the
strongest existing wired-only model (Creamer, Leifer & Pillow, connectome-
constrained latent linear dynamical system, LDS) so that comparisons are like for
like.

Layers:

1. Chemical synapses (wired connectome)
2. Gap junctions (electrical synapses)
3. Synaptic sign (excitatory / inhibitory), derived from the neurotransmitter
   atlas plus postsynaptic receptor expression
4. Neuropeptide ("wireless") layer, short / mid / long diffusion range
   (Ripoll-Sánchez et al. 2023)
5. Monoamine layer (dopamine, serotonin, tyramine, octopamine)

### Research questions (core paper)

> **(a) Nested layer contributions.** Starting from the wired-only
> connectome-constrained LDS (chemical + gap junction mask, signs learned), how
> much does each added layer — expression-derived sign, neuropeptide layer
> (short, mid or long range), monoamine layer — improve prediction of held-out
> signal-propagation data (Randi et al. 2023, wild type), and is each gain larger
> than that of a **degree- and density-matched shuffled layer**? The number of
> free parameters is reported for every model.
>
> **(b) Causal test with *unc-31*.** *unc-31* mutants are defective in
> dense-core-vesicle release. If the real wireless layers capture real
> extrasynaptic signalling, removing them from a model trained on wild-type
> animals should predict the measured **wild-type vs *unc-31*** differences in
> signal propagation, and removing **shuffled** wireless layers should not.
> Because *unc-31* also affects some monoamine release, (b) tests the wireless
> layers **together**; separating neuropeptides from monoamines must come from the
> model comparison (layer-specific lesions), not from the mutant itself.

Hypotheses, metrics, model list, tests and decision rules are fixed in
`notes/preregistration.md` **before any modelling**. Anything not listed there is
labelled *exploratory*.

Out of scope for the core paper (possible later extension): timescale-separated
models of spontaneous activity and behavioural state (freely moving whole-brain
data, e.g. Atanas et al. 2023; serotonin / tyramine perturbation data).

### Approach

1. Reproduce Creamer et al.'s connectome-constrained LDS on the same Randi data
   and the same train/test animal split, using their public code
   (github.com/Nondairy-Creamer/Creamer_LDS_2024, MIT licence) and data
   (OSF qxhjd), and check that we recover their published numbers.
2. Build the static multilayer network on Creamer's neuron set (aligned layers,
   common neuron index) and the matched shuffled layers.
3. Add our layers inside that framework (as extra entries of the weight mask, or
   as sign constraints), fit nested models with identical fitting settings, and
   evaluate on held-out wild-type animals and on *unc-31* animals (never used for
   fitting).

### Data sources (each must be verified before use — see notes/lit_review.md)

| Layer / use | Source |
|---|---|
| Wired connectome (mask) | As in Creamer et al.: White 1986 (JSH, N2U) + Witvliet 2021 (datasets 7, 8), via NemaNode; Cook et al. 2019 for checks |
| Neurotransmitter identity | Wang et al. 2024 (Hobert lab) neurotransmitter atlas |
| Single-neuron gene expression | CeNGEN (Taylor et al. 2021) |
| Peptide–receptor pairs | Beets et al. 2023 |
| Neuropeptide connectome | Ripoll-Sánchez et al. 2023 (short / mid / long range) |
| Monoamine layer | Ripoll-Sánchez et al. 2023 monoamine network if released; otherwise Bentley et al. 2016 (choice recorded in decisions.md before fitting) |
| Signal propagation atlas, wild type + *unc-31* | Randi et al. 2023, OSF e2syt (`exported_data.tar.gz`, `exported_data_unc31.tar.gz`) |
| Preprocessed atlas data used by Creamer et al. | OSF qxhjd (`2025_creamer_lds.zip`) |
| Spontaneous whole-brain activity (later extension only) | Atanas et al. 2023 / WormWideWeb |

## Rules (always follow)

- **Never invent data, numbers, results or citations.** If a download fails or a
  host is blocked, **stop and tell the user which host**; do not substitute
  synthetic data unless the user explicitly asks for it.
- **Every cited paper must have a DOI or arXiv/bioRxiv link that was actually
  opened.** Mark preprints as **unreviewed**. Record citations in
  `notes/lit_review.md` with the date the link was checked.
- **Every result must be reproducible from a script with a fixed random seed.**
  Record the exact command in `notes/research_log.md`.
- **Compare every model against null models** (shuffled layers of the same
  density) and **evaluate on held-out data** whenever parameters are added or
  fitted. **Always report the number of free parameters.**
- **Follow `notes/preregistration.md`.** Held-out wild-type test animals and all
  *unc-31* data are never used for fitting, model selection or hyperparameter
  choice; they are evaluated only after all preregistered fits are finished. Any
  analysis or model variant not in the preregistration is labelled
  **exploratory** in code, notes and paper.
- **Record every non-obvious modelling choice and its reason** in
  `notes/decisions.md`.
- **At the end of each phase:** update `notes/research_log.md` (what was done,
  results with numbers, open questions, next step), commit, and push.
- **Language:** explain reasoning and results to the user in **Persian**; keep
  code, comments, commit messages and notes in **English**.

### Engineering rules

- Keep **species-specific** code (loaders, neuron-name mapping) in
  `src/data/<species>/` (e.g. `src/data/celegans/`). Everything in
  `src/network/`, `src/models/` and `src/evaluation/` must be **species-agnostic**:
  it takes neuron lists and adjacency arrays, never hard-coded worm neuron names.
  Adding another species (e.g. Drosophila) should only require a new
  `src/data/<species>/` package.
- **Where computation runs.** This Claude Code session only writes code, runs
  unit tests on tiny inputs and reads results. Every analysis, benchmark and fit
  runs elsewhere — primarily **Kaggle Notebooks** (4 CPU cores, optional GPU),
  or the user's machine, a university cluster or Colab — through
  `scripts/run_job.py` (on Kaggle/Colab launched by the fixed notebook
  `notebooks/kaggle_runner.ipynb`, which runs the jobs listed in
  `kaggle/jobs.toml`). Each run's outputs and record are pushed to GitHub under
  `results/runs/<run_id>/` and read from there.
- **Use all cores.** Entry-point scripts call `src.compute.setup()` before
  importing numpy (BLAS uses every available core). Independent tasks (shuffles,
  seeds, simulation replicates) use `src.compute.parallel_map` (one worker per
  core, 1 BLAS thread each); the two are never nested. Creamer et al.'s code
  parallelises over animals with MPI: run it with `run_job.py --mpi <cores>`.
- **GPU is optional, never required.** Code may use a GPU through
  `src.compute.torch_device()` only where a benchmark shows it helps; it must run
  and give the same results (within float tolerance) on CPU. No GPU package is
  pinned in `requirements.txt` (Kaggle/Colab provide PyTorch).
- **Long jobs are resumable.** Every fit has a single command-line entry point
  in `scripts/` that takes `--seed`, saves atomic checkpoints with
  `src/checkpoint.py` (location `WORM_CHECKPOINT_DIR`), checks
  `src.compute.should_stop()` every iteration, and exits with code 75 when it
  stopped at the time limit; rerunning the same command resumes it. Results are
  identical whether or not a job was interrupted.
- Third-party model code (Creamer et al., MIT licence) is installed or vendored
  with its licence and exact commit recorded; our changes to it are kept in a
  separate, clearly marked module so the reproduction can be checked against the
  unmodified code.
- **Data licensing:** third-party raw data (OSF, figshare, supplementary files)
  are never redistributed — not committed, not uploaded as Kaggle datasets made
  public, not attached to the paper. We publish only download scripts (with
  checksums) and our derived results.
- Raw data goes in `data/` (gitignored). Everything in `data/` must be
  re-downloadable with `scripts/download_data.py`; store checksums of downloaded
  files so changes are detected.
- Derived, small, versionable outputs go in `results/`; figures in
  `results/figures/`. Large derived arrays are not committed.
- Pin all dependencies in `requirements.txt`. Pins are chosen to support
  Python ≥ 3.11 (Kaggle Notebooks).
- Notebooks are for exploration and figures only; any number that enters
  `notes/` or `paper/` must come from a script in `scripts/`.
- Commits are authored by the repository owner; never add AI attribution or
  `Co-Authored-By` lines.

## Folder layout

```
.
├── CLAUDE.md               # this file: goal, rules, layout, how to run
├── README.md
├── requirements.txt        # pinned dependencies (Python >= 3.11)
├── data/                   # raw downloads (gitignored), re-created by scripts/download_data.py
├── kaggle/
│   └── jobs.toml           # what the Kaggle notebook runs next (edit this, not the notebook)
├── scripts/                # entry points; every result is produced by a script here
│   ├── download_data.py
│   ├── run_job.py          # runs one script as a recorded job; --push sends results to GitHub
│   ├── remote_runner.py    # Kaggle/Colab: venv + runs the jobs in kaggle/jobs.toml
│   └── check_env.py        # platform check: cores, BLAS, parallel map, GPU
├── src/
│   ├── config.py           # paths (DATA_DIR, RESULTS_DIR, run_dir()) and global seed
│   ├── compute.py          # cores, BLAS threads, optional GPU, deadline, parallel_map
│   ├── checkpoint.py       # atomic checkpoints for resumable long jobs
│   ├── publish.py          # commit + push run outputs (token from GITHUB_TOKEN)
│   ├── data/               # species-specific loaders
│   │   └── celegans/       # C. elegans loaders (connectomes, atlases, activity)
│   ├── network/            # generic multilayer network construction, null models
│   ├── models/             # generic dynamical models (nested layer sets)
│   └── evaluation/         # generic metrics, held-out splits, layer-contribution tests
├── tests/                  # pytest unit tests
├── notebooks/              # exploration and figures (Kaggle-compatible)
│   └── kaggle_runner.ipynb # FIXED 2-cell notebook: pull repo, run scripts/remote_runner.py
├── results/
│   ├── runs/<run_id>/      # one folder per job: run.json, summary.md, log.txt, outputs
│   └── figures/
├── notes/
│   ├── lit_review.md       # verified citations (DOI/link, date checked, preprint flag)
│   ├── preregistration.md  # hypotheses, metric, model list, tests, decision rules, power plan
│   ├── research_log.md     # per-phase log: what, results with numbers, commands, next step
│   └── decisions.md        # non-obvious modelling choices and their reasons
└── paper/                  # manuscript drafts
```

## How to run

### Local (Linux / macOS)

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python scripts/download_data.py          # download all raw data into data/
pytest -q                                # run unit tests
python scripts/<script_name>.py --seed 0 # every analysis script takes a seed
```

The data directory defaults to `./data`; override with the environment variable
`WORM_DATA_DIR`. Results go to `./results` (override with `WORM_RESULTS_DIR`).

### Kaggle Notebooks (where all computation runs)

The Kaggle notebook is **fixed**: `notebooks/kaggle_runner.ipynb` has two cells
that never change. Cell 1 pulls the latest `main`; cell 2 runs
`scripts/remote_runner.py`, which reads **`kaggle/jobs.toml`** from the
repository. To run something new, change `kaggle/jobs.toml` (and the scripts) in
the repository, merge to `main`, then press *Run All* (or *Save Version → Save &
Run All* to run in the background) in the same Kaggle notebook. No re-import.

1. One-time: import `notebooks/kaggle_runner.ipynb` into Kaggle once (or paste
   its two cells); create a GitHub fine-grained token for this repository only
   (Contents: read and write) and attach it as the Kaggle Secret `GITHUB_TOKEN`;
   Settings → Internet on.
2. The runner installs `requirements.txt` in a clean venv (`/tmp/worm-venv`),
   optionally downloads data (`download = [...]`), and runs each job through
   `scripts/run_job.py`, which records the exact command, code commit, hardware,
   package versions, timings, log and output checksums in
   `results/runs/<run_id>/` and pushes that folder to `main` when the job ends.
   Outputs larger than 50 MB stay in `large/` (not committed).
3. Read the results on GitHub; copy the command from `run.json` into
   `notes/research_log.md`.

The same works on any machine:

```bash
python scripts/run_job.py --push --branch main --time-budget-h 11 -- scripts/<script_name>.py --seed 0
```

Jobs stopped at the time budget (exit code 75) resume from their checkpoint
when the same command is run again with the same checkpoint directory
(`WORM_CHECKPOINT_DIR`). A fresh Kaggle session starts with an empty disk, so
for multi-session fits the checkpoint directory must be persistent storage; how
this is done on Kaggle is decided in Phase 4, once checkpoint sizes are known.

## Research phases (planned)

0. Project setup (done).
1. Novelty check (done: `notes/lit_review.md`) and preregistration
   (`notes/preregistration.md`, must be approved by the user before Phase 3).
2. Data acquisition and verification: download Randi WT + *unc-31* data and
   Creamer's preprocessed data (OSF), connectomes, neurotransmitter atlas, CeNGEN,
   peptide and monoamine layers; write loaders; check neuron-name consistency.
   **Run the preregistered power analysis as soon as the atlas data are loaded.**
3. Static multilayer network on Creamer's neuron set: aligned layers, sign
   assignment, degree- and density-matched shuffled layers; layer statistics.
4. **Reproduce Creamer et al.'s connectome-constrained LDS** on the same Randi
   data and the same train/test animal split, with their public code; check
   against their published numbers and released trained models; benchmark the
   fitting time on our CPU budget.
5. Nested multilayer LDS fits inside that framework (all preregistered variants
   and shuffled nulls, identical fitting settings), with parameter counts.
6. Confirmatory evaluation (test set unlocked only after all preregistered fits
   are finished): (a) held-out wild-type animals; (b) *unc-31* lesion test.
7. Paper.

Each phase ends with a research-log entry, a commit and a push.
