# Preregistration — multilayer connectome-constrained LDS (core paper)

- **Status: DRAFT v0.1 (2026-12-09), awaiting user approval.** Once approved, it
  is frozen with a git tag (`prereg-v1`). Any later change is a new version that
  states what changed, why, and whether any test data had been seen.
- **No model has been fitted and no Randi / *unc-31* data have been downloaded**
  when this draft was written. The only quantities already known come from the
  literature: Creamer et al. report held-out correlation 0.15 vs train–test
  reproducibility 0.16 on all wild-type pairs.
- Items marked **[DECIDE]** are choices proposed here that need the user's
  confirmation before freezing.

---

## 1. Framework and data (fixed)

- **Model class:** Creamer et al. latent linear dynamical system
  `x_t = W x_{t-1} + Σ_j B_j u_{t-j} + noise`, `y_t = x_t + d + v_t`, fitted by EM
  with their code (github.com/Nondairy-Creamer/Creamer_LDS_2024, commit
  `bba43302d50a`, MIT licence). Same settings as their paper configuration
  (`submission_params/slurm_example.yml`): 1 dynamics lag, 45 input lags, diagonal
  `Q`, `R`, identity emissions, neurons measured in < 10% of recordings removed,
  first 120 samples dropped, AWCL/AWCR excluded.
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
  animals until every preregistered fit (Section 4) is finished. Exception: the
  reproduction check of the baseline M0 (Section 7), whose result is already
  published. Any choice needing validation (e.g. number of EM iterations) uses an
  inner split of the 80 training animals only.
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
2. **NOWIRE** — pairs with **no wired path of length ≤ 2** in the chemical ∪ gap
   mask (no direct connection and no two-step path, direction from stimulated to
   responding neuron; gap junctions undirected). [DECIDE] A literal "no wired path
   of any length" subset is expected to be almost empty because the wired graph
   is close to strongly connected; its size will be reported. Secondary subset:
   NODIRECT (no direct wired connection).
3. **UNCDIFF** — pairs whose response differs between WT and *unc-31*: pairs with
   ≥ 3 stimulation events in the WT test animals and ≥ 3 in *unc-31* animals, and
   a per-pair two-sided permutation test on event-level response amplitudes
   (10,000 permutations) significant at Benjamini–Hochberg q < 0.05.
   Uses WT **test** animals only, so that no training animal enters the target.
   Fallback (preregistered): if UNCDIFF has < 30 pairs, the H3 target becomes all
   pairs measured in both strains (≥ 3 events each), with the continuous
   difference as target.

Subset membership depends only on anatomy and measured data, never on model
predictions.

## 3. Hypotheses (each can fail)

**H1 — expression-derived sign.** Constraining the sign of chemical-synapse
weights to the sign predicted from presynaptic transmitter identity (Wang et al.
2024) and postsynaptic ionotropic receptor expression (CeNGEN) improves held-out
`r` on ALL more than constraining with **shuffled signs** (same edges constrained,
signs permuted across those edges, preserving the numbers of + and − edges).
*Fails if* `r(M1) − mean r(M1-shuf)` is not > 0 (test in Section 5).

**H2 — wireless layers in wild type.** Adding (a) the neuropeptide layer
(primary: **short range**) and (b) the monoamine layer to the weight mask improves
held-out `r` on **NOWIRE** more than adding a **degree- and density-matched
shuffled layer** of the same type.
*Fails if* the real-minus-shuffle difference is not > 0, separately for (a) and
(b).

**H3 — *unc-31* causal test.** In the full model trained on WT (M3), removing the
real wireless edges (peptide + monoamine weights set to 0) predicts the measured
WT − *unc-31* STAM differences on UNCDIFF better than removing the wireless edges
of the matched shuffled-layer model does.
Statistic: `c = corr(ΔSTAM_pred, ΔSTAM_meas)` with
`ΔSTAM_pred = STAM(model) − STAM(model with wireless weights zeroed)` and
`ΔSTAM_meas = STAM(WT test animals) − STAM(unc-31 animals)`.
*Fails if* `c(M3) − mean c(M3-shufW)` is not > 0.
Because *unc-31* also reduces some monoamine release, H3 tests peptides and
monoamines **together**. Separation (secondary, H3s): the same statistic with
only peptide edges zeroed vs only monoamine edges zeroed, each against its own
shuffled counterpart.

## 4. Model variants (complete list)

All fitted with identical settings, on the same 80 training animals, same neuron
set. "Mask" = entries of `W` allowed to be non-zero. Gap-junction and chemical
edges are merged into one mask as in Creamer et al.; new layers add mask entries
for pairs not already in it.

| ID | Definition | Role |
|---|---|---|
| M0 | Wired mask (chemical ∪ gap, Creamer's 4 connectomes), signs free | Baseline, reproduction |
| M0-full | All entries free (Creamer's released fully connected model, not refitted) | Reference only |
| M0-shufmask | Creamer's released permuted-mask model, not refitted | Reference only |
| M1 | M0 + sign constraints on chemical edges with an unambiguous predicted sign; other edges free | H1 |
| M1-shuf | As M1, signs permuted across the constrained edges | H1 null |
| M2s | M1 + neuropeptide short-range edges | H2a (primary range) |
| M2m | M1 + neuropeptide mid-range edges | secondary |
| M2l | M1 + neuropeptide long-range edges | secondary |
| M2s/m/l-shuf | M1 + shuffled peptide layer, same number of added entries, same in/out degree of added entries | H2a null / secondary nulls |
| M3 | M2s + monoamine edges | H2b, H3 |
| M3-shufMA | M2s + shuffled monoamine layer (matched as above) | H2b null |
| M3-shufW | M1 + shuffled peptide layer + shuffled monoamine layer | H3 null |
| MA1 | M1 + monoamine edges (no peptides) | secondary (H3s, order effect) |
| MA1-shuf | M1 + shuffled monoamine layer | secondary null |

- **Shuffles:** S = 20 independent draws per null [DECIDE: may be reduced to a
  preregistered minimum of 10 if the compute benchmark (Phase 4) shows 20 is not
  feasible; the number is fixed before any test evaluation]. Seeds 1000–1019.
  Degree-preserving shuffles use directed edge swaps (≥ 10 × number of edges
  swaps) restricted to pairs not in the parent mask and not self-pairs.
- **Sign constraints** are imposed in the EM M-step as bound constraints on each
  row of `W` (bounded least squares). Sign rule (fixed before fitting, gene lists
  in `decisions.md`): excitatory if the postsynaptic neuron expresses only
  cation-channel receptors for the presynaptic transmitter, inhibitory if only
  anion-channel receptors, otherwise unconstrained; gap junctions unconstrained.
- **Parameter counts** reported for every model: non-zero mask entries of `W`,
  sign-constrained entries, input weights `B`, `Q`, `R`, `d`.
- **Fitting budget:** every augmented model (real and shuffled) is warm-started
  from the same fitted M0 (new entries initialised at 0) and run for the same
  number of EM iterations K. K is chosen on the inner training split before any
  test evaluation and is the same for all models. [DECIDE: warm-start vs. full
  refit — warm-start makes the study feasible on CPU, see Section 8.]
- Anything else (other ranges, weighting by number of peptide–receptor couples,
  nonlinear models, spontaneous-activity data) is **exploratory**.

## 5. Statistical tests and decision rules

**Paired hierarchical bootstrap** (10,000 resamples, seed 0): resample held-out
WT animals with replacement (and, for H3, *unc-31* animals independently),
recompute measured STAMs, then recompute every model's statistic on the same
resample; resample the S shuffle draws with replacement within each bootstrap.
For each primary test the quantity is

`E = stat(real) − mean_s stat(shuffle_s)`,

and the one-sided p-value is the fraction of bootstrap `E ≤ 0` (with the +1
correction). Also computed: `G = stat(real) − stat(parent)` (parent = model
without the layer: M0 for M1, M1 for M2x and MA1, M2s for M3).

**Primary confirmatory family (4 tests), Holm–Bonferroni, familywise α = 0.05,
one-sided:**

| Test | Real vs null | Subset | Statistic |
|---|---|---|---|
| P1 (H1) | M1 vs M1-shuf | ALL | `r` |
| P2 (H2a) | M2s vs M2s-shuf | NOWIRE | `r` |
| P3 (H2b) | M3 vs M3-shufMA | NOWIRE | `r` |
| P4 (H3) | M3 vs M3-shufW, lesion of wireless edges | UNCDIFF | `c` |

**Secondary family:** all other model/subset combinations in Section 4 and the
H3s separation, Benjamini–Hochberg q = 0.05, reported as secondary.

**Smallest effect size of interest (SESOI):** 10% of the subset's train–test
reproducibility, i.e. `0.1 × r_rep(subset)` for P1–P3 (≈ 0.016 on ALL if
`r_rep` ≈ 0.16), and 0.10 in correlation units for `c` in P4. [DECIDE]

**Decision rules for each layer test:**

- **Layer helps:** Holm-adjusted p < 0.05 for `E > 0` **and** the 95% bootstrap
  CI of `G` lies above 0 (the real layer beats both its shuffled control and the
  model without it).
- **Layer hurts:** the 95% CI of `G` lies below 0 (adding the real layer lowers
  held-out performance), whatever the shuffle comparison.
- **No evidence of an effect:** everything else. If in addition the 90% CI of `E`
  lies within ±SESOI, it is reported as **evidence of a negligible effect**
  (equivalence by two one-sided tests); otherwise as **inconclusive**.
- A test flagged as underpowered by the power analysis (Section 6) is still run
  and reported, with the flag.

## 6. Power analysis plan (run as soon as the atlas data are loaded, before any fit)

Goal: the smallest effect `E` (minimum detectable effect, MDE) that each primary
test can detect with 80% power at its worst-case Holm level (one-sided
α = 0.05 / 4 = 0.0125), given the noise in the atlas and the number of animals.

Inputs, all measured from the data (none assumed):

1. Number of WT training and test animals, number of *unc-31* animals, number of
   stimulation events per pair in each.
2. Sizes of ALL, NOWIRE, NODIRECT and UNCDIFF.
3. Train–test reproducibility `r_rep` per subset: correlation of STAMs between
   training and test animals (Creamer reported ≈ 0.16 on ALL); split-half
   reliability of `ΔSTAM_meas` (WT test vs *unc-31*) on UNCDIFF.

Procedure:

- **Noise of the paired difference.** The bootstrap SD of a difference in `r`
  depends mostly on the measured STAMs, which are shared by both models. Proxy
  before any fit: two predictors that already exist without fitting our models —
  (i) training-animal STAMs and (ii) the predictions of Creamer's released
  connectome-constrained model (`models/connectome_constrained.pkl`) — compared on
  each subset; bootstrap over test animals gives `SD_boot(Δr)` for a realistic
  pair of correlated predictors. For P4, the same with ΔSTAM targets.
- **Shuffle-draw variance.** Unknown before fitting; bounded using the spread of
  `r` across 20 random predictors of matched correlation structure (permutations
  of Creamer's predicted STAMs within subset) and updated with the real shuffle
  spread after Phase 5. With S draws it adds `SD_shuf² / S` to the variance of E.
- **MDE:** `MDE = (z_{1−0.0125} + z_{0.80}) × sqrt(SD_boot² + SD_shuf² / S)`,
  reported in raw `r` and as a fraction of `r_rep`. A simulation check repeats
  this by adding a planted improvement of size δ to the proxy predictor and
  counting detections over 1,000 bootstrap replicates.
- **Ceiling for P4:** the maximum attainable `c` is limited by the split-half
  reliability of `ΔSTAM_meas`; if that reliability is < 0.2, P4 is flagged as
  underpowered.

Outputs (written to `results/prereg/power.json` and this file, with the exact
command in `research_log.md`): MDE per primary test, ratio MDE / SESOI.

Pre-agreed consequences (to be confirmed by the user):

- MDE ≤ SESOI: proceed as planned.
- SESOI < MDE ≤ 2 × SESOI: proceed; the test is reported as having limited power.
- MDE > 2 × SESOI: test flagged **underpowered**; options to put to the user before
  any fit: (a) animal-level k-fold cross-validation so that every WT animal is a
  test animal once (fold 1 = Creamer's split), (b) merge NOWIRE with NODIRECT,
  (c) accept and report as underpowered.
- [DECIDE] Optional positive control, only with the user's explicit approval
  because it uses simulated data: simulate recordings from the fitted M0 with a
  planted wireless layer of known size and check that the pipeline detects it.

## 7. Reproduction criterion for the baseline (Phase 4)

M0 must reproduce Creamer et al. within tolerance before Phase 5 starts:
held-out STAM correlation 0.15 ± 0.02 and relative correlation 0.92 ± 0.05 on ALL,
and the released `connectome_constrained.pkl` must give the same numbers through
our evaluation code (difference < 0.005). If not reproduced, stop and report.

## 8. Compute feasibility (to be measured in Phase 4)

Creamer's README: a full fit takes ~40 h on a desktop (80 animals, 154 neurons),
~10 h on 10 CPUs. Section 4 implies 7 fitted real models (M0, M1, M2s, M2m, M2l, M3, MA1) +
7 nulls × S draws (S = 20 → 147 fits; S = 10 → 77 fits). The two reference models
(M0-full, M0-shufmask) are Creamer's released fits and are not refitted. Full refits are therefore infeasible on Kaggle CPU sessions; the plan
relies on warm-starting from M0 with K EM iterations. The Phase 4 benchmark
measures time per EM iteration on the Kaggle CPU; if the total still exceeds the
budget, the options (reduce S to 10, drop M2l/MA1 secondary models, or more
compute) are put to the user **before** any test evaluation.

## 9. Change log

- v0.1 (2026-12-09): first draft.
