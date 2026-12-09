# Preregistration — multilayer connectome-constrained LDS (core paper)

- **Status: FROZEN v1 (2026-12-09), approved by the user; git tag `prereg-v1`.**
  Any later change is a new version that states what changed, why, and whether
  any test data had been seen. The values fixed later by preregistered rules
  (SESOI numbers, K, S, R) are added as a new version before any fit they
  govern, without changing any rule.
- **No model has been fitted and no Randi / *unc-31* data have been downloaded**
  when this version was frozen; nothing in `data/` had been opened. The only quantities already known come from the
  literature: Creamer et al. report held-out correlation 0.15 vs train–test
  reproducibility 0.16 on all wild-type pairs.
- Everything not listed here is **exploratory**, and is labelled so in code,
  notes and paper.

---

## 1. Framework and data (fixed)

- **Model class:** Creamer et al. latent linear dynamical system
  `x_t = W x_{t-1} + Σ_j B_j u_{t-j} + noise`, `y_t = x_t + d + v_t`, fitted by EM
  with their code (github.com/Nondairy-Creamer/Creamer_LDS_2024, commit
  `bba43302d50a`, MIT licence). Same settings as their paper configuration
  (`submission_params/slurm_example.yml`): 1 dynamics lag, 45 input lags,
  diagonal input weights per lag, diagonal `Q`, `R`, identity emissions (fixed),
  neurons measured in < 10% of recordings removed, first 120 samples dropped,
  AWCL/AWCR excluded, 200 EM steps for a full fit.
- **Wired connectome (mask):** exactly Creamer's `load_anatomical_data`
  (`comb_style='or'`): the four NemaNode files shipped with their code
  (`white_1986_jsh`, `white_1986_n2u`, `witvliet_2020_7`, `witvliet_2020_8`);
  chemical synapse `j → i` if any file lists ≥ 1 chemical synapse from j to i
  (directed); gap junction `i — j` if any file lists ≥ 1 electrical synapse
  (undirected, entered in both directions); the M0 mask is chemical ∪ gap ∪
  diagonal.
- **Data:** Randi et al. 2023 atlas. Wild type (WT): Creamer's preprocessed
  recordings (OSF qxhjd, `2025_creamer_lds.zip`, sha256 `7a80fd4c241ba0023dfba17960dbe8d8411dfc6379d0b3cbac227b343e688f7d`).
  *unc-31*: OSF e2syt `exported_data_unc31.tar.gz` (sha256 `8b99f6610dbb2d6ab0b8dd6ad15646fe1c120da25dd9bb725f36f530b2af321a`),
  preprocessed with Creamer's `create_data_set.py` settings (the *unc-31* branch of
  that script is present but commented out; we re-enable it unchanged).
- **Train/test split (WT):** Creamer's split: recordings sorted by folder name,
  80 for training, 30 held out (`hold_out='worm'`, `hold_out_start=0.9`,
  `num_data_sets=80`). **All *unc-31* animals are test data** (never used for
  fitting).
- **Test-set lock:** no model is evaluated on held-out WT animals or on *unc-31*
  animals until every preregistered fit (Section 4) is finished. Before unlock:
  - *unc-31* data are downloaded and checksummed only; the only information read
    is the inventory and stimulation metadata (number of animals, stimulated and
    recorded neurons, number of stimulation events per pair), never the response
    traces;
  - WT test animals: only the same metadata are read (needed to define which pairs
    are measured);
  - the loaders refuse to return test-animal or *unc-31* responses unless an
    unlock file `results/prereg/unlock.json` exists; it is written once, after the
    last preregistered fit, and records the date and the commit of all fits.
  Exception: the reproduction check of the baseline M0 (Section 7), whose result
  is already published. SESOI, power analysis and simulated controls use
  training animals only.
- **Response measure:** STAM (stimulus-triggered average map) exactly as in
  Creamer's code: baseline-subtracted (15 s before stimulation) stimulus-triggered
  average, integrated over the 30 s after stimulation, for each (stimulated
  neuron j, responding neuron i) pair. Measured STAMs are computed from test
  animals only; model STAMs from the model's impulse responses.

## 2. Primary metric and target subsets

**Primary metric:** Pearson correlation `r` between model-predicted STAMs and
measured STAMs of the held-out animals, over the pairs of a target subset (pairs
with ≥ 1 measured stimulation event in the test animals, as in Creamer et al.;
self-pairs excluded). A layer's contribution is a **difference in `r`** between two
models evaluated on the same pairs and animals. `r` is also reported divided by
the subset's train–test reproducibility (relative correlation), but decisions use
differences in raw `r`.

**Target subsets** (defined from data available before fitting; frozen in a file
`results/prereg/subsets.json` with a checksum, before any model is evaluated):

1. **ALL** — all measured pairs (as in Creamer et al.).
2. **NOWIRE** — ordered pairs (stimulated j → responding i, i ≠ j) with **no
   wired path of length ≤ 2** from j to i. Wired graph: Creamer's connectome
   exactly as in Section 1, restricted to the model's neuron set; chemical
   synapses directed (pre → post), gap junctions undirected and counted as wired
   in both directions. A path is a sequence of wired edges in their allowed
   direction; intermediate neurons may be any neuron of the model's neuron set.
   So `(j, i)` is in NOWIRE iff `A[i, j] = 0` and `(A²)[i, j] = 0`, with `A` the
   binary wired adjacency (rows = post, columns = pre, diagonal 0). Exploratory
   sensitivity subsets only: path length ≤ 1 (NODIRECT) and ≤ 3 (NOWIRE3); their
   sizes and results are reported as exploratory.
3. **UNCDIFF** — pairs whose response differs between WT and *unc-31*. Exact
   algorithm (script frozen with this file, run only after unlock):
   1. *Data.* WT: the 30 held-out test animals only (no training animal enters
      the target). *unc-31*: all animals, preprocessed with Creamer's
      `create_data_set.py` settings (its *unc-31* branch re-enabled unchanged).
   2. *Neurons and left/right.* Neuron identities exactly as in the preprocessed
      data; bilateral homologues (e.g. AVAL, AVAR) are **separate neurons**, never
      merged; only neurons of the model's neuron set are used; ordered pairs
      (stimulated j → responding i), i ≠ j. A bilaterally merged analysis is
      exploratory only.
   3. *Event amplitude.* For each stimulation event of j and each responding
      neuron i recorded in that animal: the single-event version of the STAM
      quantity (Creamer's STAM code applied to one event): mean of the trace in
      the 15 s before stimulation subtracted, then integrated over the 30 s after
      stimulation. Events in which i has missing data in > 50% of either window
      are dropped.
   4. *Eligibility (pair set ALLBOTH).* A pair is eligible if, in **each** strain,
      it has ≥ 3 valid events **from ≥ 2 different animals**.
   5. *Statistic.* `d = mean(WT event amplitudes) − mean(unc-31 event
      amplitudes)`. Two-sided permutation test: strain labels permuted across the
      pooled events of the pair, 10,000 permutations (seed 0), p-value
      `(1 + #{|d*| ≥ |d|}) / (10,000 + 1)`.
   6. *Threshold.* Benjamini–Hochberg over all eligible pairs; UNCDIFF = pairs with
      q < 0.05.
   7. *Fallback.* If UNCDIFF has < 30 pairs, the P4 target becomes ALLBOTH (all
      eligible pairs, continuous ΔSTAM), decided automatically by the script.
   The event-level test ignores clustering of events within animals and is
   therefore liberal; this is accepted because UNCDIFF only selects the target
   pairs; the confirmatory P4 test uses the animal-level bootstrap (Section 5).

Subset membership depends only on anatomy and measured data, never on model
predictions. ALL and NOWIRE use stimulation metadata only and are frozen before
any fit; ALLBOTH and UNCDIFF are computed at unlock.

## 3. Hypotheses (each can fail)

**H1 — expression-derived sign.** Constraining the sign of chemical-synapse
weights to the sign published by Fenyves et al. 2020 (EleganSign, NT+R method:
presynaptic transmitter + postsynaptic ionotropic receptor channel type) improves
held-out `r` on ALL more than constraining with **shuffled signs** (same edges
constrained, signs permuted across those edges, preserving the numbers of + and
− edges).
*Fails if* `r(M1) − mean r(M1-shuf)` is not > 0 (test in Section 5).

**H2 — wireless layers in wild type.** Adding (a) the neuropeptide layer
(primary: **short range**; mid and long range are preregistered secondary) and
(b) the monoamine layer (primary: Ripoll-Sánchez et al. 2023 network) improves
held-out `r` on **NOWIRE** more than adding a **shuffled layer** of the same type
with the same parameterization (Section 4: expression labels permuted across
neurons, counts preserved, density matched).
*Fails if* the real-minus-shuffle difference is not > 0, separately for (a) and
(b).

**H3 — *unc-31* causal test** (the test of the wireless layers against the
mutant; test P4). Exact procedure:

1. *Fitting:* every model is fitted on the 80 WT training animals only; no
   *unc-31* data enter any fit, model choice or setting.
2. *Predicted WT → unc-31 change:* for a fitted model, `STAM_full` = its STAM
   predictions (Creamer's model-STAM procedure: response of the fitted model to a
   stimulation of j with the fitted input weights, same baseline and 30 s window
   as the measured STAM); `STAM_lesion` = the same with **all wireless gains set
   to 0** (peptide and monoamine), every other parameter unchanged.
   `ΔSTAM_pred = STAM_full − STAM_lesion` (wild type minus "no dense-core-vesicle
   signalling").
3. *Observed change:* `ΔSTAM_meas = STAM(WT test animals) − STAM(unc-31 animals)`,
   measured STAMs computed as for H1/H2 from the animals of each strain.
4. *Statistic:* `c = Pearson corr(ΔSTAM_pred, ΔSTAM_meas)` over the target pairs.
5. *Targets:* **UNCDIFF (primary, P4)** and **ALLBOTH (all eligible pairs,
   secondary, in the BH family)**; if the fallback applies, ALLBOTH is the
   primary target and there is no separate secondary.
6. *Real vs shuffled:* real = M3; null = M3-shufW (S draws; shuffled peptide and
   monoamine layers, lesioned the same way). `E = c(M3) − mean_s c(M3-shufW_s)`.
7. *Nested gain:* the parent model without wireless layers (M1) predicts no
   change (`ΔSTAM_pred = 0`), so its `c` is defined as 0 and `G = c(M3)`.
8. *Test and decisions:* the same paired hierarchical bootstrap (WT test animals
   and *unc-31* animals resampled independently, shuffle draws resampled), the
   same p-values, Holm family, SESOI (0.10 for `c`), TOST and three outcomes as
   for H1 (Section 5).

Because *unc-31* also reduces some monoamine release, H3 tests peptides and
monoamines **together**. Separation (secondary, H3s): the same procedure with
only peptide gains set to 0 vs only monoamine gains set to 0, each against its
own shuffled counterpart lesioned the same way.

## 4. Model variants (complete list)

All fitted with identical settings, on the same 80 training animals, same neuron
set (`n` neurons after Creamer's filtering). The dynamics matrix is

`A = W + Σ_c g_c M_c`,

where `W` has free entries only on the M0 mask (chemical ∪ gap ∪ diagonal, as in
Creamer et al.), and each wireless term is a **fixed binary matrix `M_c` times
one free scalar gain `g_c`** (no free weight per wireless edge).

**Wireless-layer parameterization.**

- *Neuropeptide layer (range r ∈ {short, mid, long}):* one gain per
  peptide–receptor couple `c` (Ripoll-Sánchez et al. 2023: 92 NPP–GPCR couples,
  EC50 ≤ 500 nM, CeNGEN threshold 4). `M_c[B, A] = 1` iff neuron A expresses the
  peptide gene of `c`, neuron B expresses the receptor gene of `c`, and the pair
  is allowed by range r (Ripoll-Sánchez's anatomical restriction); else 0. The
  effective wireless weight A → B is `Σ_c g_c M_c[B, A]`.
- *Monoamine layer:* one gain per monoamine–receptor couple (14 couples in
  Ripoll-Sánchez et al.'s list, taken from Bentley et al. 2016; each receptor gene
  has one ligand, so this is one gain per monoamine receptor). `M_c[B, A] = 1` iff
  A releases the monoamine and B expresses the receptor; no range restriction (as
  in the source network).
- **Binary, not expression-scaled** (decision and reasons in `decisions.md`):
  the sum over couples equals the published Ripoll-Sánchez networks, which are
  binary per couple; CeNGEN levels are not comparable across genes; a per-couple
  gain already absorbs each couple's overall strength. Expression-scaled `M_c` is
  exploratory.
- **Entries:** `M_c` is restricted to off-diagonal pairs **outside the wired M0
  mask** (on wired pairs the free `W` entry would absorb the term and `g_c` would
  not be identifiable). Couples with no remaining entry on the model's neuron set
  are dropped; the number of gains kept is reported per layer.
- **Gains** are unconstrained real numbers (peptide and monoamine GPCRs can
  excite or inhibit), initialised at 0.
- **Data checks before any fit:** the per-couple peptide matrices are taken from
  Ripoll-Sánchez's figshare collection (individual NPP–GPCR networks, version
  `08062023`, short/mid/long range) and must sum exactly to the published
  aggregate networks of the same version. The monoamine network is published only
  as an aggregate (GitHub repository, file
  `Adjacency matrices for networks/08062023_monoamine_connectome.csv`); per-couple
  matrices are rebuilt from the couple list and the CeNGEN threshold-4 receptor
  expression file in the same repository, with each source neuron's monoamine
  identity taken from the source the authors used (Pereira et al. 2015), and are
  accepted only if they sum exactly to the published aggregate. If either check
  fails, stop and report to the user.

**Shuffled controls (same parameterization).** Each draw (seed `1000 + s`,
re-drawn until accepted) follows exactly this order of operations:

1. **(a) Permute labels.** Randomly permute the neuron labels (over the model's
   neuron set) of the binary peptide-expression matrix (neurons × peptide genes)
   and, independently, of the binary receptor-expression matrix (neurons ×
   receptor genes). Whole neuron rows move together, so the number of neurons
   expressing each gene and each neuron's set of co-expressed genes are kept.
2. **Build couples.** For every couple `c` of the real layer, the long-range
   matrix `L_c[B, A] = P_c[A] · R_c[B]` from the permuted expression (same
   couples, same number of gains as the real layer).
3. **(b) Range mask.** Multiply by the **same** anatomical range mask used for
   the real layer (short, mid or long range; long range = no restriction). The
   mask is a fixed property of neuron pairs (from Ripoll-Sánchez's anatomical
   table) and is **not** permuted.
4. **(c) Remove wired pairs.** Set to 0 every pair inside the wired M0 mask
   (chemical ∪ gap ∪ diagonal), exactly as for the real layer. The shuffle uses
   the couples kept in the real layer; a shuffled couple left with no entry
   contributes nothing (its gain stays 0 and is not counted as a free
   parameter); the number of such couples per draw is reported.
5. **(d) Density check, only now.** Count the non-zero entries of `Σ_c M_c`;
   accept the draw only if this count is within ±5% of the real layer's count
   computed after the same steps. Otherwise discard and draw again.

The real layer is defined by the same steps 2–4 applied to the unpermuted
matrices; for short and mid range it must equal the published Ripoll-Sánchez
couple networks restricted to the model's neuron set (data check above).
**Feasibility verified before freezing** (2026-12-09, static layers only, no
activity data; `python -I scripts/prereg_checks/ripoll_rebuild_check.py --figshare
<figshare CSVs> --repo <Ripoll-Sánchez repo @ 6689619> --out
results/prereg/ripoll_rebuild_check.json`): for all 92 couples on 302 neurons, the
published long-range matrix is a binary outer product (peptide × receptor
expression), and the published short- and mid-range matrices equal it times the
anatomical range mask rebuilt from the authors' anatomy table and code, exactly;
couples sharing a gene have identical expression vectors; the per-couple matrices
sum exactly to the published aggregates. So steps 2–3 reproduce the published
layer exactly, and the shuffles use the same construction. The
acceptance rate and the in/out-degree correlation with the real layer are
reported; in/out-degrees are preserved only approximately.

**Monoamine layer:** the same steps (a)–(d) with the monoamine-release matrix
(neurons × monoamines) and the monoamine-receptor matrix (neurons × receptor
genes); step (b) uses no range restriction, as for the real monoamine layer.
Sign shuffles (H1): signs permuted across the constrained edges.

**Sign constraints (M1).** Fenyves et al. 2020 S1 Data (NT+R predictions,
WormWiring connectome; S5 Data for pairs present only in their alternative
reconstructions). Sign is a property of the (presynaptic, postsynaptic) neuron
pair, so it is applied to the chemical edges of Creamer's mask by pair. An entry
of `W` is constrained (≥ 0 for "excitatory", ≤ 0 for "inhibitory") only if the
pair has a chemical synapse, an excitatory or inhibitory prediction, and **no gap
junction**; "complex", "unpredicted", pairs without a prediction, pairs with a
gap junction and the diagonal stay free. We do not build our own receptor list.

| ID | Definition | Role |
|---|---|---|
| M0 | Wired mask (chemical ∪ gap ∪ diagonal), signs free | Baseline, reproduction |
| M0-full | All entries free (Creamer's released fully connected model, not refitted) | Reference only |
| M0-shufmask | Creamer's released permuted-mask model, not refitted | Reference only |
| M1 | M0 + EleganSign sign constraints | H1 |
| M1-shuf | As M1, signs permuted across the constrained edges | H1 null |
| M2s | M1 + short-range peptide layer (per-couple gains) | H2a (primary) |
| M2m, M2l | M1 + mid- / long-range peptide layer | secondary |
| M2s-shuf, M2m-shuf, M2l-shuf | M1 + shuffled peptide layer of the same range | H2a null / secondary nulls |
| M3 | M2s + monoamine layer (Ripoll-Sánchez network) | H2b, H3 |
| M3-shufMA | M2s + shuffled monoamine layer | H2b null |
| M3-shufW | M1 + shuffled short-range peptide layer + shuffled monoamine layer | H3 null |
| MA1 | M1 + monoamine layer (no peptides) | secondary (H3s, order effect) |
| MA1-shuf | M1 + shuffled monoamine layer | secondary null |
| M3w | M2s + monoamine layer rebuilt from Wang et al. 2024 (neurons with synthesis **or** uptake of the monoamine) + the same couple list and CeNGEN threshold-4 receptor expression | secondary sensitivity |
| M3w-shufMA | M2s + shuffled version of the M3w monoamine layer | secondary null |

**Free parameters** (reported as numbers for every model once the layers are
built):

- M0: `|mask|` (non-zero entries of the M0 mask, including the diagonal) +
  `45 n` (diagonal input weights, 45 lags) + `n` (`Q`) + `n` (`R`).
- M1, M1-shuf: as M0; the number of sign-constrained entries is reported
  separately.
- M2x and shuffles: M1 + `N_pep(x)` gains; M3, M3w and shuffles: M2s + `N_MA`
  gains; MA1: M1 + `N_MA`; M3-shufW: as M3.

**Fitting.**

- M0 is fitted fully with Creamer's settings (200 EM steps).
- Every other model, real and shuffled, is **warm-started from the same fitted
  M0**: `W` = M0's `W`, projected onto the model's sign bounds (entries with the
  wrong sign set to 0); all gains = 0; input weights, `Q`, `R` = M0's. Real and
  shuffled wireless models with the same sign constraints therefore start from
  **identical** parameters. All run for the **same fixed number K of EM
  iterations**, with no early stopping and no other model-specific setting.
- **K** is fixed before any fit other than M0 from the compute budget only (no
  data-driven tuning): `K = min(200, K_budget)`, with `K_budget` from the
  benchmark in Section 8.
- M-step: `W` entries and gains enter the expected log-likelihood quadratically,
  so the joint update is a convex (bounded, for M1-based models) least-squares
  problem; it is solved to convergence (relative tolerance 1e-8). Without sign
  bounds, the per-row `W` blocks are eliminated exactly (Schur complement) and an
  `N × N` system is solved for the gains. Implemented in our own module, separate
  from the unmodified Creamer code.
- **Shuffles:** S independent draws per null model, seeds `1000 … 1000+S−1`. S
  is fixed after the Phase 4 benchmark and **before any test-set evaluation**:
  target S ≥ 50, minimum S = 20. If the benchmark shows that even S = 20 is
  not feasible, **stop and report to the user before changing anything**
  (S, K, model list or design).
- Anything else (other ranges or thresholds, expression-scaled layers, gains
  shared by peptide, nonlinear models, spontaneous-activity data) is
  **exploratory**.

## 5. Statistical tests and decision rules

**Primary test: paired hierarchical bootstrap over held-out animals** (B = 10,000
resamples, seed 0). Each resample draws held-out WT animals with replacement
(for P4 also *unc-31* animals, independently) and, independently, the S shuffle
draws with replacement; measured STAMs are recomputed from the resampled animals
and every model's statistic is computed on the same resample. For each test

`E = stat(real) − mean_s stat(shuffle_s)`  (real-layer model minus the mean of
its shuffled-layer models),

`G = stat(real) − stat(parent)` (parent = model without the layer: M0 for M1, M1
for M2x and MA1, M2s for M3 and M3w).

Bootstrap p-values (with +1 correction): `p_help = P*(E ≤ 0)`,
`p_upper = P*(E ≥ +SESOI)`, `p_lower = P*(E ≤ −SESOI)`.

**Reported with every test (descriptive, not used for decisions):** on the full
test set, the shuffle **z-score** `z = (stat(real) − mean_s stat(shuffle_s)) /
sd_s stat(shuffle_s)`, and the rank-based permutation p-value
`(1 + #{s : stat(shuffle_s) ≥ stat(real)}) / (S + 1)`, whose minimum is
`1/(S+1)`.

**Primary confirmatory family (4 tests), one-sided, familywise α = 0.05.**
Holm–Bonferroni is applied separately to the four `p_help`, to the four
`p_upper` and to the four `p_lower`.

| Test | Real vs null | Subset | Statistic |
|---|---|---|---|
| P1 (H1) | M1 vs M1-shuf | ALL | `r` |
| P2 (H2a) | M2s vs M2s-shuf | NOWIRE | `r` |
| P3 (H2b) | M3 vs M3-shufMA | NOWIRE | `r` |
| P4 (H3) | M3 vs M3-shufW, all wireless gains set to 0 | UNCDIFF (fallback: ALLBOTH) | `c` |

**Secondary family:** all other model/subset combinations in Section 4 (M2m, M2l,
MA1, M3w and their nulls; H3s separation), same statistics, Benjamini–Hochberg
q = 0.05, reported as secondary.

**Smallest effect size of interest (SESOI)** — fixed before any fit and **never
changed after seeing data**:

- P1–P3: `SESOI = 0.1 × r_rep_train(subset)`, where `r_rep_train` is the STAM
  reproducibility measured **within the 80 training animals only**: correlation
  over the subset's pairs between STAMs of two disjoint random sets of 50 and 30
  training animals (mirroring Creamer's 80/30 split), averaged over 100 random
  splits (seed 0). (v0.1 used the train–test reproducibility, which would
  require test responses before unlock.) For reference, Creamer et al.
  report train–test reproducibility ≈ 0.16 on ALL, i.e. SESOI ≈ 0.016.
- P4: `SESOI = 0.10` in correlation units of `c`.
- Computed by a script right after the training data are loaded, written to
  `results/prereg/sesoi.json` and committed (checksum recorded here) before any
  fit.

**Decision rules (three mutually exclusive outcomes, applied in this order):**

1. **Layer helps:** Holm-adjusted `p_help` < 0.05 **and** the 95% bootstrap CI of
   `G` lies above 0 (the real layer beats both its shuffled control and the model
   without it). If in addition Holm-adjusted `p_upper` < 0.05, it is reported as
   "helps, but by less than the SESOI".
2. **Layer does not help by more than the SESOI** (equivalence by two one-sided
   tests, TOST): not outcome 1, and Holm-adjusted `p_upper` < 0.05 (E is
   significantly below +SESOI). Reported with the lower bound: "equivalent within
   ±SESOI" if Holm-adjusted `p_lower` < 0.05 as well; "layer hurts" if the 95% CI
   of `E` or of `G` lies entirely below 0.
3. **Inconclusive:** everything else (the data cannot distinguish an effect of
   SESOI size from no effect).

A test flagged as underpowered (Section 6) is still run and reported, with the
flag.

## 6. Power analysis and simulated controls (before any fit other than the simulations)

Order: load WT data → SESOI (Section 5) and analytic power (6a) → build the
static layers (Phase 3) → simulated controls (6b) → report to the user → real
fits (Phase 4). All of 6a and 6b use training animals only (plus *unc-31*
metadata).

### 6a. Analytic power (minimum detectable effect)

Goal: the smallest effect `E` (MDE) each primary test can detect with 80% power
at its worst-case Holm level (one-sided α = 0.05 / 4 = 0.0125).

Inputs measured from the data (none assumed): number of WT training animals and,
from metadata only, of WT test and *unc-31* animals and stimulation events per
pair; sizes of ALL and NOWIRE (UNCDIFF size is unknown until unlock).

Procedure (pseudo-test sets of 30 training animals; the other 50 are the
pseudo-training set; 100 random splits, seed 0):

- **Noise of the paired difference.** Two predictors that need no fitting of our
  models — (i) STAMs of the 50 pseudo-training animals and (ii) predictions of
  Creamer's released connectome-constrained model (`models/connectome_constrained.pkl`;
  trained on all 80 training animals, so slightly optimistic) — are compared on
  each subset; the bootstrap over pseudo-test animals gives `SD_boot(Δr)`.
- **Shuffle-draw variance.** Bounded by the spread of `r` across 20 random
  predictors of matched correlation structure (permutations of the released
  model's predicted STAMs within subset); replaced by the real spread after the
  fits. With S draws it adds `SD_shuf² / S`.
- `MDE = (z_{1−0.0125} + z_{0.80}) × sqrt(SD_boot² + SD_shuf² / S)`, reported in
  raw `r` and as a fraction of `r_rep_train`.
- P4: analytic MDE is not computed (its noise needs *unc-31* responses); its power
  comes from the simulated controls (6b). The split-half reliability of
  `ΔSTAM_meas` is computed at unlock; if it is < 0.2, P4 is reported as having a
  low ceiling.

Output: `results/prereg/power.json` (MDE per test, MDE / SESOI).

### 6b. Simulated controls — "pipeline validation, not a result"

Always labelled exactly so in code, notes and paper. They estimate the pipeline's
power (positive control) and false-positive rate (negative control) for the
wireless tests **P2 and P4**, with the real noise level and numbers of animals.

- **Simulator:** Creamer's released connectome-constrained model (trained by
  Creamer et al. on the same 80 training animals; no test data), with its fitted
  `W`, input weights, `Q` and `R`. Each replicate simulates 80 training and 30
  test animals; stimulation schedules, recorded-neuron sets and missing-data
  patterns are copied from training animals (test-like animals drawn with
  replacement from them). For P4, simulated *unc-31* animals (number = real
  *unc-31* count from metadata) are generated by the same simulator with the
  planted wireless layer removed.
- **Positive control:** a short-range peptide layer is planted with the real
  per-couple matrices `M_c` (on pairs outside the wired mask) and gains
  `g_c = α z_c`, `z_c ~ N(0, 1)` i.i.d. (new draw per replicate). `α` is
  calibrated once, on 20 separate calibration simulations (seed 99), so that the
  expected `G` on NOWIRE of the true generating model (with vs without the
  planted layer, true parameters) equals the P2 SESOI. If the planted dynamics
  are unstable (spectral radius ≥ 1), `α` is capped and this is reported.
- **Negative control:** the same simulator with `α = 0` (no wireless effect).
- **Pipeline per replicate:** exactly the preregistered pipeline for M1 → M2s,
  M2s-shuf (S_sim = 20 draws), M3-shufW-equivalent lesion for P4, same K,
  same statistics, bootstrap and decision rules; the only shortcut is that the
  simulated M0 is warm-started from the simulator's wired parameters and run
  for K iterations instead of a full 200-step fit (optimistic for M0; stated).
- **Optimism of the shortcut:** if the compute budget (fixed with R, before the
  first replicate) allows, 3–5 positive and 3–5 negative replicates (the first
  ones by seed) are also run with a **full M0 refit** (Creamer's initialization,
  200 EM steps on the simulated training animals) followed by the same pipeline;
  the paired differences in `E`, `p_help` and outcome between shortcut and full
  refit are reported as the measured optimism. If the budget does not allow it,
  the empirical power is reported **explicitly as an upper bound**.
- **Replicates:** target R = 50 positive + 50 negative, minimum 20 + 20; R is
  fixed from the benchmark before the first replicate. Seeds `2000 … 2000+R−1`
  (positive) and `3000 … 3000+R−1` (negative).
- **Outputs:** recovery rate = fraction of positive replicates classified
  "layer helps" = **empirical power**; false-positive rate = fraction of
  negative replicates classified "layer helps"; both with Clopper–Pearson 95%
  CIs, for P2 and P4. Written to `results/prereg/controls.json`.

### Pre-agreed consequences (reported to the user before any real fit)

- Negative control: if the lower 95% CI bound of the false-positive rate is
  > 0.05, the pipeline is miscalibrated: stop, report, no real fit.
- Power (analytic MDE and empirical recovery rate):
  - MDE ≤ SESOI and recovery ≥ 0.8: proceed as planned.
  - SESOI < MDE ≤ 2 × SESOI or 0.5 ≤ recovery < 0.8: proceed; the test is
    reported as having limited power.
  - MDE > 2 × SESOI or recovery < 0.5: test flagged **underpowered**; options put
    to the user before any real fit: (a) animal-level k-fold cross-validation so
    that every WT animal is a test animal once (fold 1 = Creamer's split; k × the
    compute), (b) accept and report as underpowered.

## 7. Reproduction criterion for the baseline (Phase 4)

M0 must reproduce Creamer et al. within tolerance before Phase 5 starts:
held-out STAM correlation 0.15 ± 0.02 and relative correlation 0.92 ± 0.05 on ALL,
and the released `connectome_constrained.pkl` must give the same numbers through
our evaluation code (difference < 0.005). If not reproduced, stop and report.

## 8. Compute feasibility (measured in Phase 4, before K, S and R are fixed)

- Creamer's README: a full fit (200 EM steps) takes ~40 h on a desktop (80
  animals, 154 neurons), ~10 h on 10 CPUs (MPI over animals).
- Cost per EM iteration is dominated by the E-step (Kalman filter/smoother over
  every time point of every animal, cubic in `n`); it does not depend on the
  number of free parameters. The per-couple gain parameterization therefore does
  **not** make an iteration cheaper (the joint M-step is a small extra cost); it
  reduces the number of fitted wireless parameters from thousands of edge
  weights to ≤ 92 + 14 gains, which matters for overfitting and for fair
  real-vs-shuffle comparisons, not for time per iteration.
- Planned iterations: M0 (200) + K × [7 real augmented models (M1, M2s, M2m, M2l,
  M3, MA1, M3w) + 8 null types × S] + simulated controls R_total × (2 + S_sim) × K
  (+ simulated M0 warm-up). Example: S = 50 → 407 warm-started fits.
- Platform: Kaggle Notebooks (4 CPU cores, MPI over animals, ≤ 12 h per session,
  resumable checkpoints), or the user's machine / a cluster / Colab with the same
  command-line entry points. The Phase 4 benchmark measures seconds per EM
  iteration on the platform; then `K_budget`, S and R are fixed and recorded in
  this file (new version) **before any test evaluation**. If S = 20 does not
  fit, work **stops and is reported to the user before anything is changed**;
  likewise if R ≥ 20 + 20 does not fit.
- GPU: not used by Creamer's code; a GPU E-step is exploratory engineering and
  may be used only if it reproduces CPU results within tolerance.
- Data licensing: OSF, figshare and supplementary raw data are not redistributed;
  only download scripts (with checksums) and derived results are published.

## 9. Change log

- v0.1 (2026-12-09): first draft.
- v0.2 (2026-12-09): user decisions on the five [DECIDE] items and further
  changes, before any data download or fit: NOWIRE defined exactly (path lengths
  1 and 3 exploratory, NODIRECT no longer secondary); per-couple gain
  parameterization of all wireless layers and matching label-permutation
  shuffles; primary test = paired bootstrap of real minus mean of shuffles, z-score
  reported, S fixed after the benchmark (target ≥ 50); warm-start only with
  identical initialization and fixed K for real and shuffled models; SESOI fixed
  and measured within training animals; TOST and three outcomes; simulated
  positive and negative controls; Ripoll-Sánchez monoamine network primary and a
  Wang 2024-based monoamine layer as secondary sensitivity; EleganSign signs for
  H1; *unc-31* responses and UNCDIFF locked until all fits finish; compute section
  rewritten.
- **v1 (2026-12-09, frozen):** v0.2 approved with amendments: explicit order of
  operations for shuffled wireless layers (permute → range mask → remove wired
  pairs → density check), with the exact-rebuild check of the published peptide
  layers; exact UNCDIFF algorithm (event amplitude, ≥ 3 events from ≥ 2 animals
  per strain, event-level permutation test, BH q < 0.05, left/right kept
  separate) and ALLBOTH; exact H3 procedure (WT-only fit, lesion = all wireless
  gains 0, UNCDIFF primary and ALLBOTH secondary, G = c(M3)); 3–5 full-refit
  simulation replicates if affordable, otherwise power reported as an upper
  bound; minimum S = 20, and stop if infeasible; [CONFIRM] items approved. No
  activity data (Randi WT, *unc-31*, Creamer's preprocessed data) had been
  downloaded and nothing in `data/` had been opened; only the static
  Ripoll-Sánchez network files were downloaded, outside the repository, for the
  rebuild check.
