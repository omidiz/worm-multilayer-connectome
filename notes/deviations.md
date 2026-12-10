# Deviations from and clarifications of the preregistration

The preregistration `notes/preregistration.md` is frozen as **v1** (git tag
`prereg-v1`, a lightweight tag pointing to commit
`76a2364e7053e1356417f1ce89875eab8732dac9`) and is **never edited**. Every
deviation, clarification or added analysis is recorded here instead, with:

- a UTC timestamp;
- the type: *clarification* (no change to any preregistered rule), *deviation*
  (a preregistered rule is not followed as written) or *exploratory addition*
  (an analysis not in the preregistration; never primary, never used for
  confirmatory decisions);
- the reason;
- **what data had been seen at that point.**

Engineering changes that do not change any preregistered analysis (faster code
for the same computation, job infrastructure) are logged in `notes/decisions.md`,
not here.

---

## D1 — 2026-12-09T19:21Z — Exploratory addition: split-half (cross-selected) UNCDIFF analysis

**Data seen:** none. No activity data (Randi wild type, *unc-31*, Creamer's
preprocessed data) had been downloaded; nothing in `data/` had been opened.

**Issue (double-dipping in P4).** UNCDIFF (preregistration Section 2.3) is
selected with the 30 wild-type (WT) test animals and all *unc-31* animals, using
the per-pair event-level difference `d`. P4 then evaluates
`c = corr(ΔSTAM_pred, ΔSTAM_meas)` over UNCDIFF, where `ΔSTAM_meas` is computed
from the **same** animals; `d` and `ΔSTAM_meas` are nearly the same quantity
(both are baseline-subtracted, 30-s-integrated responses averaged over events,
differing only in event weighting).

**Effect on the real-vs-shuffled comparison (`E`).** Both the real and the
shuffled models are fitted on the 80 WT training animals only, so their
predictions are independent of the noise in the test animals, and the selection
uses measured data only, identically for every model. If the real wireless
layers relate to the true WT → *unc-31* change no better than the shuffled ones,
`E` remains centred at 0: the selection does not inflate the false-positive rate
of P4. The bootstrap keeps UNCDIFF fixed and does not repeat the selection, so its
intervals are conditional on the selected pair set.

**Effect on absolute effect sizes.** When a true relation exists, they are
inflated: (i) winner's curse — `|ΔSTAM_meas|` on selected pairs is overestimated
(noise that pushed a pair over the threshold stays in the evaluated value);
(ii) extreme-group selection — dropping pairs with small differences increases
the correlation between predicted and measured change. Hence `c(M3)`,
`G = c(M3)` (no shuffle subtracted) and `|E|` overstate what would be found on
all pairs or in an independent replication, and comparisons with the P4 SESOI
(0.10) are optimistic: outcome 1 ("helps") is easier and the TOST equivalence
outcome harder to reach than on unselected pairs. ALLBOTH is not affected (its
eligibility uses event counts, not response sizes).

**Exploratory analysis added (not primary; P4 and all decision rules unchanged).**
Run at unlock, after the primary P4 analysis, by a script frozen before unlock:

1. Split the WT test animals and, independently, the *unc-31* animals into two
   halves by animal (half sizes ⌊n/2⌋ and ⌈n/2⌉), seeds `5000 … 5099` (100
   random splits).
2. In half A, select UNCDIFF_A with exactly the preregistered UNCDIFF algorithm
   (eligibility, event-level permutation test, BH q < 0.05; the ≥ 2 animals per
   strain rule applied within the half).
3. In half B, compute `ΔSTAM_meas,B` and `c`, `E` and `G` for M3 vs M3-shufW on
   UNCDIFF_A. Then swap A and B.
4. Report the mean over the 200 directed splits of `c(M3)`, `E` and `G`, with the
   2.5–97.5% range across splits, next to the primary P4 result and the ALLBOTH
   result. If UNCDIFF_A has < 30 pairs in a split, that split uses ALLBOTH_A and
   the number of such splits is reported.
5. Interpretation: the difference between the primary (same-animal) and the
   cross-selected estimates measures the selection inflation. This analysis is
   labelled **exploratory** in code, notes and paper; it has lower power (half
   the animals per role) and is never used for a confirmatory decision.

---

## D2 — 2026-12-09T19:21Z — Clarification: where the values fixed by preregistered rules are recorded

**Data seen:** none (as in D1).

The preregistration (header and Sections 4, 5, 8) says that the values fixed
later by preregistered rules (SESOI numbers, K, S, R) are "added as a new
version" of the preregistration file before any fit they govern. Because the
frozen file is never edited, these values are instead written by their scripts
to `results/prereg/*.json` (`sesoi.json`, `power.json`, and later the compute
budget file with K, S and R), committed with their SHA-256, and referenced from
an entry in this file before any fit they govern. No rule that fixes these values
changes.

---

## D3 — 2026-12-09T19:33Z — Deviation: number of *unc-31* animals for the P4 simulations taken from the paper, not from metadata

**Data seen:** no activity data opened. The Randi WT export and Creamer's
preprocessed data were being downloaded; the *unc-31* archive is downloaded and
checksummed only (never extracted, listed or read). Only the published full text
of Randi et al. 2023 was read.

**Preregistered rule:** Section 6b sets the number of simulated *unc-31* animals
to "the real *unc-31* count from metadata", and Section 6a uses *unc-31*
metadata for the power inputs.

**Change:** the user decided (2026-12-09) that the *unc-31* archive stays locked
and is not opened before unlock, not even for metadata. The count is therefore
taken from the published paper: **18 *unc-31* animals**, stated twice in Randi et
al. 2023, Nature 623:406–414 (https://doi.org/10.1038/s41586-023-06683-4; full
text read from PMC10632145, XML downloaded by `scripts/download_data.py`, source
`randi2023_paper`, checked 2026-12-09):

- main text, section "Extrasynaptic signalling also drives neural dynamics":
  "we measured the signal propagation of unc-31-mutant animals defective for
  dense-core-vesicle-mediated release (Extended Data Fig. 7a; 18 individuals)";
- Extended Data Fig. 7 legend, panel a: "(n = 18 animals)".

**Consequences:** the per-animal stimulation schedules of the simulated *unc-31*
animals are drawn from WT training animals (as Section 6b already specifies for
test-like animals), not from the *unc-31* recordings. If, at unlock, the archive
holds a different number of usable *unc-31* recordings, the difference is
reported; the simulations are not rerun. ALLBOTH eligibility (which needs
*unc-31* event counts and, for "valid events", the missing-data pattern of the
response traces) is computed at unlock only.

## D4 — 2026-12-09T19:51Z — Deviation: Creamer's released models were not fitted on our training split

**Data seen:** response traces of the 80 preregistered WT **training** animals
(split `hold_out_start = 0.9`), preprocessed with Creamer's own code to obtain
the exact training neuron set; missing-data masks (`nan_mask.txt`, metadata) of
all 110 recordings; the three released model files. No response trace of a WT
test animal was read; the *unc-31* archive is untouched (checksummed only).

**Finding** (`scripts/phase2/check_released_models.py`, run
`results/runs/20261209T194333Z_check_released_models_seed0_35639bf/released_models.json`):
the released models store no animal list, only the neuron set, which Creamer's
loader derives from the training animals. Our exact training set has **155
neurons**; all three released models have **154**. Only ours: AIBL, IL2R, RIFL,
SABVL; only released: AVBR, IL2L, RMGL. So the released models were **not**
fitted on our 80 training animals. The neuron set computed from the missing-data
masks alone equals the exact set on our split (no difference), and none of the
110 contiguous 80/30 splits that Creamer's `load_data` can produce with these
110 recordings gives the released set by that approximation (closest: 4
differences, e.g. RID and RIS are in the released set and in almost no
candidate). The released models were therefore most likely fitted on another
version of the data (other recordings or identifications), not on a split of the
OSF qxhjd data.

**Preregistered rules affected:**

1. **6a(ii)** assumes the released model was "trained on all 80 training
   animals". Change: the noise of the paired difference (`SD_boot`) and the
   shuffle-draw spread (`SD_shuf`) are computed with predictor (i) (STAMs of the
   50 pseudo-training animals; permutations of its STAMs within subset) as the
   **primary** input. Predictor (ii) (released model, mapped to our neurons; the
   4 neurons it lacks are excluded for it) is computed as a **sensitivity**
   analysis. The MDE used in the pre-agreed decision rules is the **larger** of
   the two (conservative).
2. **6b simulator** is "Creamer's released connectome-constrained model (trained
   on the same 80 training animals)". Change: the simulator is **our own M0**,
   fitted on the 80 training animals with Creamer's code and settings (200 EM
   steps, as Section 5 already prescribes for M0). M0 uses no test data, so the
   test-set lock is unchanged; the only change is that M0's fit precedes the
   simulated controls (Section 6 order: "simulated controls → report → real
   fits" becomes "M0 fit → simulated controls → report → all other fits").
   M0's held-out evaluation still waits for unlock, except for the Section 7
   reproduction check, which the preregistration already exempts.
3. **Section 7** requires the released `connectome_constrained.pkl` to give
   Creamer's published numbers through our evaluation code (difference < 0.005).
   This remains a check of our evaluation code (same model, Creamer's evaluation
   vs ours), but because its training animals are unknown, some of our test
   animals may have been in its training set; its absolute held-out numbers on
   our split are reported with that caveat. M0's own criterion (0.15 ± 0.02 and
   0.92 ± 0.05 on ALL) is unchanged; if it fails, the data-version difference is
   reported as a candidate explanation, and the preregistered "stop and report"
   rule still applies.

**Released models as warm start:** not used (decision recorded in
`notes/decisions.md`).

## D5 — 2026-12-10T19:41Z — Clarification: reading the monoamine source tables (M3, M3w)

**Data seen:** static layer files only (Ripoll-Sánchez networks and inputs,
Pereira 2015 Table 2, Wang 2024 Supp. File 2, CeNGEN) and the model's neuron set
(from the 80 training animals, D4). No activity data were used for this.

**Preregistered rule (Section 4):** monoamine per-couple matrices are rebuilt from
the couple list and the authors' CeNGEN threshold-4 receptor expression, "with
each source neuron's monoamine identity taken from the source the authors used
(Pereira et al. 2015)", and accepted only if they sum exactly to the published
aggregate. The authors' own table
(`20230605_Neurotransmitters_Expression_(L.Pereira et al. 2015 Hobert lab).csv`,
read by their script) is **not** in their repository.

**Clarification (M3, primary).** Read from Pereira 2015 Table 2 (article XML):
serotonin = entries containing "5HT", dopamine = "DA", octopamine = "Octopamine",
tyramine = "Tyramine". With every "5HT" neuron counted, the rebuild differs from
the published aggregate in 665 entries; **excluding AIM (L/R), RIH, VC4 and VC5
as serotonin senders reproduces the aggregate exactly** (all 302 × 302 entries;
run `results/runs/20261210T194055Z_data_checks_seed0_356c0ea`). The per-couple
matrices of M3 are built with this reading, which is the only one tried besides
"all 5HT neurons", and passes the preregistered exact-sum check. AIM and RIH are
serotonin-uptake neurons without synthesis (Wang et al. 2024 Supp. File 2,
"5-HT (uptake)"); for VC4 Wang et al. write that it "is capable of
synthesizing 5-HTP (based on dim and varaible tph-1 expression) but not 5-HT
(based on lack of bas-1 expressoin)" (sic; VC5 has the same entry). Senders: 5-HT: ADFL/R, HSNL/R, I5, NSML/R; DA: ADEL/R,
CEPDL/DR/VL/VR, PDEL/R; octopamine: RICL/R; tyramine: RIML/R.

**Clarification (M3w, secondary).** "Neurons with synthesis **or** uptake" is read
from Wang et al.'s three neurotransmitter columns: a monoamine counts if it is
named in any of them, including "uptake", "alternative synthesis/uptake
mechanism" and entries marked "*" (dim/variable); entries starting with "male"
are ignored; "5-HTP" and "unknown monoamine" do not count. Result: 5-HT adds
AIML/R, RIH, VC4, VC5, URXL/R to the M3 senders; DA, octopamine and tyramine
senders are the same as in M3.

**Monoamine density (paper 0.0236 vs file 0.0315).** Not a property of our
reading: the published aggregate itself has 2,866 non-zero off-diagonal entries
(BCT `density_dir` = 2,866 / (302·301) = 0.0315; 0.0317 with the 15 diagonal
entries). No subset of the four monoamines gives 0.0236 (all subsets listed in
the data-check report). The peptide densities quoted in the same sentence of the
paper (short 0.3437, mid 0.4429) match the authors' later `01022024` aggregates
(0.3437, 0.4428), not the `08062023` version (0.3444, 0.4439), so the paper's
densities were most likely computed on a later network version for which no
monoamine file is published. The preregistered layer is the published
`08062023` monoamine file (Section 4), which our per-couple matrices reproduce
exactly; the paper's 0.0236 is reported as unexplained and is not used.

## D6 — 2026-12-10T19:45Z — Clarification: mid-range and long-range peptide layers are identical on the model's neuron set

**Data seen:** static layers and the model's neuron set (from the 80 training
animals). No activity data were used for this.

**Finding** (`results/runs/20261210T194440Z_build_layers_seed0_24e2dda/layers.json`):
restricted to the 155 model neurons, Ripoll-Sánchez's mid-range mask allows every
pair, so the mid-range peptide layer equals the long-range layer (88 gains,
12,073 entries after removing wired pairs). The short-range layer differs (86
gains, 8,705 entries).

**Consequence:** M2m and M2l (secondary models) are the same model, and with the
same seeds and the same shuffle stream (layer key "peptide") M2m-shuf and
M2l-shuf are the same draws. Each is fitted once and its result is reported under
both names, stating that they coincide on this neuron set. No preregistered test
or decision rule changes; the secondary BH family keeps both entries (identical
p-values).

## D7 — 2026-12-10T20:10Z — Clarification of D4 item 1: which predictors enter the analytic power calculation (6a)

**Data seen:** response traces of the 80 WT training animals (as in D4); the
released model files. No WT test response, no *unc-31* data.

D4 item 1 called predictor (i) the "primary" input to `SD_boot` and predictor
(ii) a "sensitivity" analysis. A paired difference `Δr = r(A) − r(B)` needs two
predictors, so the wording is made precise here; the implementation
(`scripts/phase2/sesoi_power.py`) was written to this text:

1. **Preregistered pair (6a as written):** A = predictor (i) (STAMs of the 50
   pseudo-training animals), B = predictor (ii) (Creamer's released
   connectome-constrained model, mapped to our neurons; pairs involving the 4
   neurons it lacks are excluded). `SD_shuf` from 20 permutations of the released
   model's predicted STAMs within subset (as written).
2. **Released-model-free pair (D4):** A, B = STAMs of two disjoint random halves
   (25 + 25) of the 50 pseudo-training animals; `SD_shuf` from 20 permutations of
   predictor (i)'s STAMs within subset.
3. Both pairs use the same 100 splits (seed 0), B = 1,000 bootstrap resamples of
   the 30 pseudo-test animals per split (6a does not state B), and correlations
   over the pairs where the pseudo-test STAM and every predictor are defined;
   SDs are pooled over splits as root mean squares.
4. **The MDE used by the pre-agreed decision rules is the larger of the two**
   (conservative), as D4 already states. Both are reported.

No decision rule changes.

## D8 — 2026-12-10T20:10Z — Clarification: ALL and NOWIRE computed from metadata only, with Creamer's NaN-relevant preprocessing

**Data seen:** as D7; for the 30 WT test animals, metadata only (stimulation
times and targets, neuron identities, `nan_mask.txt`); no test response values.

Section 5 requires ALL and NOWIRE to "use stimulation metadata only". A pair is
"measured" when its STAM is defined (Creamer's `get_impulse_response_functions`,
window 15 s / 30 s), which depends on where the preprocessed traces are missing.
We reproduce the missing-data pattern from metadata by passing a surrogate trace
(0 where recorded, NaN where `nan_mask.txt` marks missing) through the
NaN-relevant steps of Creamer's preprocessing (start-index cut, interpolation
around each stimulation, his `nan_convolve` filter, AWCL/AWCR removal, alignment
to the model's neurons) (`src/data/celegans/creamer.py: surrogate_aligned`). Two
data-dependent steps that can add missing values cannot be reproduced without the
responses and are skipped: a failed photobleach fit (whole neuron missing) and
values > 5. **Check on the 80 training animals:** the surrogate gives 17,780
defined pairs, the real preprocessed data 17,778 (2 surrogate-only pairs, 0
real-only). At unlock, pairs in ALL / NOWIRE whose real test STAM is undefined
simply drop out of the correlation (as for any undefined STAM); the frozen sets
are not changed.

Frozen file: `results/prereg/subsets.json`, SHA-256
`35356851ef09b2c0507e3e14ecbf6367b4eda772ba802db5fbdd1192c8352d16`
(run `results/runs/20261210T195021Z_subsets_seed0_f7824d3`). Sizes: ALL 9,987
ordered pairs, NOWIRE 5,603; exploratory NODIRECT 9,092, NOWIRE3 3,639. 137 of
the 155 model neurons are stimulated in the test animals; events per ALL pair:
median 3, mean 4.30, 17.5% of pairs with a single event.

## D9 — 2026-12-10T20:25Z — Record (D2): SESOI and analytic power values fixed by the preregistered rules

**Data seen:** response traces of the 80 WT training animals; the released model
files; metadata of the 30 WT test animals (for the subsets, D8). No WT test
response, no *unc-31* data. No model of ours has been fitted.

Run `results/runs/20261210T195032Z_sesoi_power_seed0_f7824d3`
(`python scripts/phase2/sesoi_power.py --seed 0`, code commit f7824d3):

- `results/prereg/sesoi.json`, SHA-256
  `ed150d50cb833f0b7a6c81b63edf24cace173eecdeda05ee4c4dc5d739c5f994`:
  `r_rep_train` ALL 0.2325, NOWIRE 0.2144 (mean over 100 splits, 50 vs 30
  training animals) → **SESOI P1 = 0.0233, P2 = P3 = 0.0214, P4 = 0.10**.
- `results/prereg/power.json`, SHA-256
  `03b7f5f6bb3f09f5f3205501bab1acca9a6439e989a29b6004b7a36334365b1c`
  (MDE used = larger of the two predictor pairs, D7):
  P1 MDE 0.096 (S = 20) / 0.096 (S = 50) = 4.1 × SESOI;
  P2, P3 MDE 0.113 / 0.113 = 5.3 × SESOI. The released-model-free pair alone
  gives 0.070 (P1) and 0.094 (P2, P3), still > 2 × SESOI.

By the pre-agreed rule (Section 6a, "Pre-agreed consequences"), P1–P3 are
**analytically underpowered** (MDE > 2 × SESOI). The empirical recovery rate (6b)
is not yet known. The options in the preregistration — (a) animal-level k-fold
cross-validation (k × the compute), (b) accept and report as underpowered — are
put to the user before any real fit; nothing is changed here.
