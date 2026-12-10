# Preregistration v2 — PROPOSAL (DRAFT, NOT FROZEN, NOT APPROVED)

> **Written after seeing training-data-only power and compute analyses.** This
> draft was written on 2026-12-10, after the v1 stop rule was triggered
> (`notes/decisions.md`, "Outcome of the preregistered stop rule"). Before
> writing it we had seen: the response traces of the 80 WT **training** animals;
> SESOI and analytic power of v1 (`results/prereg/sesoi.json`,
> `results/prereg/power.json`, D9); the EM timing benchmark (job (a), CPU only);
> the predictive log-likelihood of Creamer's three released models on the 80
> training animals (planning run `v2_power_released`, Section 6 below);
> metadata (stimulation schedule, missing-data pattern) of the 30 WT test
> animals (D8). **No response of a WT test animal and no *unc-31* data (beyond
> the archive checksum and the paper's animal count) have been seen.** No model
> of ours has been fitted. The test set and *unc-31* stay locked
> (`src/data/celegans/lock.py`).
>
> v1 (`notes/preregistration.md`, tag `prereg-v1`) stays unchanged. Everything
> in v1 not changed here (data, split, Creamer configuration, layers, shuffle
> construction, test-set lock, licensing) carries over. Items marked **[DECIDE]**
> need the user's choice before freezing.

---

## 1. Why v2

v1's primary tests (STAM correlation on ALL / NOWIRE) are analytically
underpowered: MDE 0.096 (P1) and 0.113 (P2, P3) = 4.1× and 5.3× the SESOI;
power at the SESOI ≈ 0.07 and 0.05; the bootstrap over the 30 test animals
dominates, so more shuffles do not help (MDE at S = 20 and S = 50 are equal to
three decimals). STAM correlations use one number per (stimulated, responding)
pair, mostly from 1–3 stimulation events, and discard almost all recorded time
points. v2 uses every recorded value of every held-out animal.

## 2. Primary estimand

**Held-out one-step-ahead predictive log-likelihood (LL) of the recorded
activity**, from the Kalman filter of each fitted model, on the 30 held-out WT
animals (Creamer's split, unchanged).

- Per animal `a` and model `m`: `ℓ_a(m) = (1 / N_a) Σ_{t ≥ 60} log N(y_t[o_t];
  ŷ_t[o_t], S_t[o_t, o_t])`, the sum over **observed entries only** (`o_t` =
  neurons recorded at step t; missing entries do not contribute), divided by the
  number `N_a` of observed values: **nats per observed value**. The first 60
  samples (30 s) are a burn-in and are not scored. Code:
  `src/evaluation/predictive_ll.py` (exact; unit test against a naive
  implementation: `tests/test_predictive_ll.py`).
- Held-out conventions = Creamer's defaults for a new animal: emissions offset =
  per-neuron mean of the animal's own trace (`estimate_emissions_offset`; the
  same for every model, so it cancels in paired differences up to its
  interaction with the dynamics), initial mean 0, initial covariance I. The
  stimulation inputs of the held-out animal are given to the model (as in v1).
- Animals are weighted equally (mean of `ℓ_a` over animals), so long recordings
  do not dominate.
- **Contrast** for each test: `E = mean_a [ℓ_a(real) − mean_s ℓ_a(shuffle_s)]`
  and `G = mean_a [ℓ_a(real) − ℓ_a(parent)]`, as in v1 Section 5.
- **Test:** paired hierarchical bootstrap over held-out animals (B = 10,000,
  seed 0) and, independently, over the S shuffle draws; `p_help`, `p_upper`,
  `p_lower`, TOST and the three outcomes exactly as v1 Section 5.

Why this estimand: it uses every observed value of each animal (on average ≈ 148,000 observed values per training animal after the burn-in,
stage A: 11,855,851 over 80 animals) instead of
~1–3 events per pair; it is the quantity EM maximises on the training animals,
so the held-out value directly measures generalisation; it needs no subset
definition; and it is computed by the same filter for every model.

**Known limitations (stated in advance).** (i) One-step-ahead LL is dominated by
each neuron's own autocorrelation and the noise model; connectivity enters
through the cross-neuron terms, so effects of any layer are small in absolute
nats. The SESOI (Section 4) is therefore scaled to the LL effect of the wiring
itself, not to an absolute number. (ii) It measures prediction of spontaneous
and evoked activity together, not signal propagation specifically; STAM-based
measures remain as secondary (Section 3). (iii) Gains in LL can come from the
noise model; Q and R are fitted identically for real and shuffled layers, so
this affects G more than E.

**Secondary estimands (BH family, q = 0.05):** (a) the same LL restricted to
the 30 s after each stimulation event (evoked activity, closer to v1); (b) the
v1 STAM correlations on ALL and NOWIRE (reported with their v1 power flag);
(c) multi-step (k = 2, 10, 60 samples) predictive LL. **[DECIDE]** whether (a)
should instead be co-primary.

## 3. Model set (reduced)

Same parameterization, construction and shuffle algorithm as v1 Section 4.

| ID | Definition | Null (S draws) | Test |
|---|---|---|---|
| M0 | Wired mask (chemical ∪ gap ∪ diagonal), signs free | — | baseline, reproduction (v1 Section 7) |
| M1 | M0 + EleganSign sign constraints | M1-shuf (signs permuted over constrained edges) | Q1 |
| M2s | M1 + short-range peptide layer (86 gains) | M2s-shuf | Q2 |
| M3 | M2s + monoamine layer, Ripoll-Sánchez (14 gains) | M3-shufMA | Q3 |

- **Dropped:** M2m and M2l (identical on our neuron set, D6), MA1, M3w and their
  nulls. They may be run later as **exploratory** only.
- **Primary family (Holm, 3 tests):** Q1 (M1 vs M1-shuf), Q2 (M2s vs M2s-shuf),
  Q3 (M3 vs M3-shufMA), statistic = held-out predictive LL (Section 2).
- ***unc-31* (v1 H3) [DECIDE]:** v2 proposes it as **secondary**, with the same
  LL estimand: `ΔLL_unc(m) = mean over unc-31 animals of [ℓ(m with all wireless
  gains = 0) − ℓ(m)]`, real M3 vs M3-shufW (S draws), predicted > 0 (removing
  real wireless layers should help predict the mutant; removing shuffled ones
  should not). Cost: +S fits (M3-shufW). Alternative: drop H3 from the core
  paper. The STAM-based v1 P4 is kept only as exploratory.
- Free parameters: as reported in Phase 2 (M0/M1 9,458; M2s 9,544; M3 9,558).

## 4. SESOI for the new estimand

**Rule:** `SESOI_LL = 0.1 × Δ_wire`, where `Δ_wire` is the mean per-animal
held-out predictive-LL gain (nats per observed value) of the wired-mask model
over the same model with a **shuffled wired mask** (Creamer's permuted-mask
control), measured on **training animals only**.

Reasoning:
- It is in the units of the estimand and scales with how much predictive
  information connectivity carries in this model class and data at all.
- "Real wiring vs shuffled wiring" is the established contrast in this
  framework (Creamer et al.); a wireless layer whose contribution to held-out
  prediction is below one tenth of what the wiring diagram itself contributes
  over a random wiring of the same density would not change the biological
  conclusion that the wiring diagram is the main structure; it mirrors v1's
  "10% of the attainable" rule.
- It does not depend on the layer being tested, and is fixed before any layer
  fit.

**Where Δ_wire comes from [DECIDE]:**
- (i) *Final, preferred:* our own pilot fits (Section 6, stage B): M0 and
  M0-shufmask fitted on 50 training animals, `Δ_wire` measured on the other 30
  training animals (out of sample, our split, our preprocessing). Costs one
  extra full fit.
- (ii) *Provisional, available now:* Creamer's released connectome-constrained
  vs shuffled-mask models evaluated on our 80 training animals (stage A,
  Section 6). **In-sample** for those models (D4: most of our training animals
  were probably in their training set), and their split is unknown; used for
  planning only.

Provisional value (stage A, in sample, planning only): 0.000287 nats per
observed value (Section 6).

## 5. Compute plan

Cost unit: one EM iteration on the 80 training animals (`t_it`). Measured so far
(development container, CPU, not Kaggle): `t_it` = 318 s (our exact batched
E-step) and 1,606 s (unmodified Creamer code, one process). **Kaggle GPU P100
and MPI-4 timings: pending (job (a)); all hours below are ESTIMATES at the CPU
value until then.**

**Iterations: fixed K, identical for every augmented fit (as v1), not a
tolerance rule.** A tolerance tied to SESOI_LL (e.g. stop when the training LL
gains less than SESOI_LL / 10 per observed value over 5 iterations) was
considered first, but stage A shows that Creamer's EM still gains more than the
provisional SESOI_LL per 10 iterations after 200 iterations from its
initialization, so such a rule would never stop within budget, and different
stopping points for real and shuffled fits would add a model-specific setting.
Proposed rule: M0 is fitted with Creamer's 200 iterations; every augmented fit
(real and shuffled) is warm-started exactly as in v1 and run for the same
`K = min(200, K_budget)` iterations, `K_budget` from job (a) (**[DECIDE]**,
planning value 50). Convergence is reported, not used: for every fit, the
training-LL gain over its last 5 iterations; and in stage B, E on the
pseudo-test animals at K/2 and at K (if they differ by more than SESOI_LL, the
results are reported as "not converged at K").

**S = 20** shuffle draws per null (minimum of v1; more draws do not reduce the
MDE when the animal bootstrap dominates — to be re-checked with the stage-B
shuffle spread).

**Simulated controls — cheapest valid design:**
- *Negative control (no extra fits):* within the stage-B pilot, each of the
  shuffle fits is in turn treated as the "real" layer against the remaining
  ones, and the full decision rule is applied on the pseudo-test animals.
  Under the null (real layer exchangeable with its shuffles) the fraction of
  "layer helps" outcomes estimates the false-positive rate. Assumption, stated:
  exchangeability of shuffles is the null being tested; the leave-one-out tests
  share shuffles and are correlated, so the estimate is descriptive.
- *Positive control (planted layer), reduced:* simulator = the stage-B pilot M0
  (our fit on 50 training animals; not a released model, D4) with the real
  short-range peptide couple matrices planted at gains `g_c = α z_c`, α
  calibrated so that the expected ΔLL of the true models equals SESOI_LL
  (computed with the filter, no fitting); R = 10 replicates (seeds 2000–2009),
  each with 80 simulated training animals, fits of M2s and 5 shuffles
  warm-started from the true wired parameters, same K.
  Reported: recovery of the planted gains, bias of E, and the fraction "helps"
  (Clopper–Pearson CI, wide by design). **Power decisions use the analytic MDE
  from the stage-B variance components, not this fraction** (R = 10 cannot
  estimate power precisely); the control checks that the pipeline can find a
  planted effect without bias.

**Iteration budget (K = 50 planning value):**

| Block | Iterations (formula) | K = 50 | Hours at 318 s/it (ESTIMATE) |
|---|---|---|---|
| Stage-B pilot (50 animals ≈ 0.625 cost): M0p + M0p-shufmask (200 each) + M2s + 10 shuffles | 0.625 × (400 + 11 K) | 594 | 52 |
| Main: M0 (200) + 3 real + 3 × 20 shuffles | 200 + 63 K | 3,350 | 296 |
| + H3 secondary (M3-shufW, 20 draws) [DECIDE] | + 20 K | + 1,000 | + 88 |
| Positive control: 10 × (1 + 5) fits | 60 K | 3,000 | 265 |
| **Total (with H3)** | | **7,944** | **≈ 700** |

M0 fits take 200 iterations each. With v1 (K = 200,
S = 20, R = 20 + 20) the estimate was ≈ 19,000 h. Whether v2 is feasible on
Kaggle depends on the GPU time per iteration from job (a).

## 6. Power for the new estimand (training animals only)

**Stage A — done here, no fits (planning only).** Run
`results/runs/20261210T211709Z_v2_power_released_seed0_1f9edca` (command in
`notes/research_log.md`). Creamer's released models (connectome-constrained,
shuffled-mask, fully connected) evaluated with the v2 estimand on the 80
training animals; paired per-animal differences `wire` (constrained −
shuffled mask) and `full` (fully connected − constrained); SD of the mean over
30 pseudo-test animals (100 random 30-animal subsets of the 80, 1,000 bootstrap
resamples each); provisional SESOI = 0.1 × mean(wire); MDE = 3.083 × SD_boot
(one-sided α = 0.0125 as in v1's four-test family — slightly conservative for
v2's three tests, z sum 2.970; 80% power; shuffle term set to 0 — optimistic).
Because the effect of a layer is unknown without fitting it, the noise of a
layer contrast is bracketed by three assumptions:

- **A (pessimistic):** a layer's per-animal noise is as large as that of the
  wiring contrast;
- **A2:** as large as that of adding dense off-mask weights (fully connected −
  constrained), the closest released analogue of adding a wireless layer;
- **B (optimistic):** noise proportional to the effect (same coefficient of
  variation across animals as the wiring contrast).

Results (`results/runs/20261210T211709Z_v2_power_released_seed0_1f9edca/v2_power_released.md`)

| Released model | Mean ℓ (nats per observed value) |
|---|---|
| connectome-constrained | 0.64697 |
| shuffled mask | 0.64409 |
| fully connected | 0.67635 |

| Contrast | Mean | SD over animals | Fraction of animals > 0 | Mean / SD | SD_boot (30 animals) | MDE |
|---|---|---|---|---|---|---|
| wire (constrained − shuffled mask) | 0.00287 | 0.00556 | 0.80 | 0.52 | 0.00100 | 0.00310 |
| full (fully connected − constrained) | 0.02938 | 0.07185 | 0.95 | 0.41 | 0.01309 | 0.04034 |

Provisional SESOI_LL = 0.1 × 0.00287 = **0.000287 nats per observed value**.

| Noise assumption for a layer contrast | MDE / SESOI | Power at SESOI |
|---|---|---|
| A: as noisy as the wiring contrast | 10.8 | 0.025 |
| A2: as noisy as adding dense off-mask weights | 140 | 0.013 |
| B: noise proportional to effect | 1.08 | 0.73 |

**Reading.** (1) Even the wiring itself vs a shuffled wiring — in sample for
these models — improves held-out-style LL in only 80% of animals (mean / SD =
0.52); with 30 animals its MDE (0.0031) is about equal to its own size. (2) For
a layer effect of SESOI size, power is between 0.025 and 0.73 depending on how
the per-animal noise of a layer-vs-shuffle contrast scales; **stage A cannot
show that v2 is adequately powered**; only fitted layers (stage B) can. A
real-vs-shuffled layer contrast changes far fewer parameters (86 gains) than
either released contrast, which argues for the lower noise of B, but this is
an assumption. (3) The fully connected model gains 0.029 in sample, where
Creamer et al. found no out-of-sample advantage: the in-sample bias of stage A
is large, so its numbers are for planning only.

**Convergence of the released fits (from their stored training-LL
trajectories):** 90% / 99% / 99.9% of the 200-iteration improvement reached at
iterations 30–32 / 80–93 / 159–169; the last 10 iterations still gained
4.0–6.1 × 10⁻⁴ nats per observed value (normalised by our 80 animals' count,
approximate), **more than the provisional SESOI_LL**. EM from Creamer's
initialization is therefore not converged at the SESOI scale after 200
iterations (consequence for Section 5 below).

Honest limits of stage A: in-sample LL for the released models (their training
animals are unknown, D4); 154 released neurons, not our 155; no fitted wireless
layer, so the real noise of a layer-vs-shuffle contrast is only bracketed; the
shuffle-draw variance is not included.

**Stage B — Kaggle pilot job (specified, not run).** Needs fits, so it runs on
Kaggle after job (a):

- Script (to write): `scripts/phase4/pilot_v2.py --seed 0` (resumable, checkpoints,
  exit 75), run via `kaggle/jobs.toml`, GPU P100 if job (a) shows the GPU E-step is
  equivalent and faster.
- Data: the 80 training animals only; fixed pseudo-split (seed 0): 50
  pseudo-training, 30 pseudo-test.
- Fits: M0p (Creamer init, 200 iterations); M0p-shufmask (Creamer's
  mask-permutation procedure, 200); M2s-p and 10 M2s-shuf-p (warm start from
  M0p, K iterations, with E also recorded at K/2). Optional extension: M1-p + 10
  M1-shuf-p and M3-p + 10 M3-shufMA-p (+22 fits).
- Outputs on the 30 pseudo-test animals: per-animal ℓ for every model;
  `Δ_wire` → final SESOI_LL (if rule (i) is chosen); SD_boot of E and SD_shuf
  across draws → **MDE for Q2 at S = 20**; leave-one-shuffle-out negative
  control; training-LL gain over the last 5 iterations per fit.
- **What the pilot may change:** only the go / no-go decision (Section 7). The estimand, model set, SESOI rule and tests are frozen before the
  pilot runs. The pilot's mean real-vs-shuffle difference is reported, but it is
  computed on training animals that also enter the confirmatory fits, so it is
  not a result and cannot change the design.
- Cost: ≈ 594 iterations at K = 50 (≈ 52 h at the CPU value; GPU pending).

## 7. Decision rule if the new estimand is also underpowered

Classification as in v1 Section 6 (MDE ≤ SESOI: adequate; ≤ 2 × SESOI:
limited power; > 2 × SESOI: underpowered), using the stage-B MDE for Q2 (the
central wireless question) and, if the extension is run, Q1 and Q3.

1. **Q2 adequate or limited:** freeze v2 (with the stage-B numbers recorded)
   and run the main fits.
2. **Q2 underpowered, but MDE ≤ 2 × SESOI with a single primary test** (one
   test at α = 0.05 instead of three Holm tests at worst-case 0.05 / 3: z sum
   2.486 instead of 2.970, MDE × 0.84): offer the user a one-test design (Q2, or one pooled wireless
   test M3 vs M3-shufW) before anything else.
3. **Still underpowered:** do not run the confirmatory fits on the Randi atlas.
   Options put to the user, in this order of recommendation:
   (a) the alternative route — a new preregistration on spontaneous whole-brain
   activity with NeuroPAL identities (more animals and much longer recordings),
   reusing the layers and the fast filter;
   (b) publish the methods and the negative power result (exact layer rebuild,
   matched shuffles, the fast exact E-step, and the finding that the atlas
   cannot resolve layer contributions of meaningful size in this model class);
   (c) accept and report as underpowered (not recommended: the expected outcome
   is "inconclusive").
4. In every case the test set and *unc-31* stay locked until a frozen
   preregistration says otherwise.

## 8. Open items before freezing

- [DECIDE] H3 as LL-based secondary or dropped.
- [DECIDE] SESOI source (i) pilot or (ii) released models.
- [DECIDE] evoked-window LL as secondary or co-primary.
- [DECIDE] K (after job (a)).
- Job (a) timings on Kaggle (GPU P100, MPI-4).
- Stage-B pilot results.
