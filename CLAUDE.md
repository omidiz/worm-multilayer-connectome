# CLAUDE.md — worm-multilayer-connectome

## Project goal

Build a whole-brain **multilayer dynamical model of *C. elegans*** (302 neurons)
that combines all known communication layers, and **quantify how much each layer
contributes to explaining measured neural activity**.

Layers:

1. Chemical synapses (wired connectome)
2. Gap junctions (electrical synapses)
3. Synaptic sign (excitatory / inhibitory), from the neurotransmitter atlas plus
   receptor expression
4. Neuropeptide ("wireless") layer, from peptide–receptor pairs and expression
5. Monoamine layer (dopamine, serotonin, tyramine, octopamine)

### Research question

> How much does each communication layer (chemical, electrical, sign,
> neuropeptide, monoamine) add to our ability to predict (a) stimulus-evoked
> signal propagation and (b) spontaneous whole-brain activity, beyond what the
> previous layers already explain — and is that gain larger than the gain from a
> shuffled layer of the same density?

### Approach

1. Build the static multilayer network (one aligned adjacency tensor per layer,
   common neuron index).
2. Build dynamical models that add layers one at a time (**nested** models:
   L1 ⊂ L1+L2 ⊂ L1+L2+L3 ⊂ …).
3. Measure each layer's contribution to predicting
   - the signal propagation atlas (Randi et al. 2023, incl. mutant data), and
   - spontaneous whole-brain activity (e.g. Atanas et al. 2023 / WormWideWeb),
   always on **held-out data** and against **shuffled-layer null models**.

### Data sources (each must be verified before use — see notes/lit_review.md)

| Layer / use | Source |
|---|---|
| Wired connectome | Cook et al. 2019; Witvliet et al. 2021 |
| Neurotransmitter identity | Hobert lab neurotransmitter atlas |
| Single-neuron gene expression | CeNGEN (Taylor et al. 2021) |
| Peptide–receptor pairs | Beets et al. 2023 |
| Neuropeptide connectome | Ripoll-Sánchez et al. 2023 |
| Monoamine multilayer connectome | Bentley et al. 2016 |
| Signal propagation atlas (+ mutants) | Randi et al. 2023 |
| Spontaneous whole-brain activity | Atanas et al. 2023 / WormWideWeb |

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
- CPU only. No GPU-specific dependencies.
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
├── scripts/                # entry points; every result is produced by a script here
│   └── download_data.py
├── src/
│   ├── config.py           # paths (DATA_DIR, RESULTS_DIR) and global seed
│   ├── data/               # species-specific loaders
│   │   └── celegans/       # C. elegans loaders (connectomes, atlases, activity)
│   ├── network/            # generic multilayer network construction, null models
│   ├── models/             # generic dynamical models (nested layer sets)
│   └── evaluation/         # generic metrics, held-out splits, layer-contribution tests
├── tests/                  # pytest unit tests
├── notebooks/              # exploration and figures (Kaggle-compatible)
├── results/
│   └── figures/
├── notes/
│   ├── lit_review.md       # verified citations (DOI/link, date checked, preprint flag)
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

### Kaggle Notebooks

Enable **Internet** in the notebook settings (needed for `git clone` and data
downloads), then in the first cells:

```python
!git clone https://github.com/omidiz/worm-multilayer-connectome.git
%cd worm-multilayer-connectome
!pip install -q -r requirements.txt   # restart the kernel afterwards if numpy/scipy changed
import os
os.environ["WORM_DATA_DIR"] = "/kaggle/working/data"
!python scripts/download_data.py
```

Run analyses with `!python scripts/<script_name>.py --seed 0` so that the exact
command can be copied into `notes/research_log.md`.

## Research phases (planned)

0. Project setup (done).
1. Novelty check (done: see notes/lit_review.md).
2. Data acquisition and verification: write loaders, verify every source and
   its citation, check neuron-name consistency across datasets.
3. Static multilayer network: aligned layers, basic statistics, shuffled-layer
   null models of matched density.
4. Nested dynamical models: add layers one at a time; count free parameters.
5. Evaluation on the signal propagation atlas (held-out stimulations, mutants).
6. Evaluation on spontaneous whole-brain activity (held-out animals).
7. Paper.

Each phase ends with a research-log entry, a commit and a push.
