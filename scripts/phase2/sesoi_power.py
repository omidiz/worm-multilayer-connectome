"""Phase 2 step 5b: SESOI (Section 5) and analytic power (Section 6a), training animals only.

SESOI. For P1-P3: ``SESOI = 0.1 x r_rep_train(subset)``, where ``r_rep_train`` is
the correlation, over the subset's pairs, between the STAMs of two disjoint
random sets of 50 and 30 of the 80 training animals, averaged over 100 random
splits (seed 0). P4: SESOI = 0.10 (fixed).

Analytic power (6a). On the same 100 splits (50 pseudo-training / 30
pseudo-test animals):
- SD_boot: SD of a paired difference of correlations, ``dr = r(A) - r(B)``,
  over B = 1000 bootstrap resamples of the 30 pseudo-test animals. Pairs of
  predictors (deviations D4, D7):
    * preregistered: A = STAMs of the 50 pseudo-training animals (predictor i),
      B = Creamer's released connectome-constrained model (predictor ii; its
      training animals are unknown, D4);
    * released-model-free: A, B = STAMs of two disjoint random halves (25 + 25)
      of the pseudo-training animals.
- SD_shuf: SD of r across 20 permutations, within the subset, of a predictor's
  STAMs (preregistered: the released model's; released-model-free: predictor i).
- ``MDE = (z_{1-0.0125} + z_{0.8}) sqrt(SD_boot^2 + SD_shuf^2 / S)`` for S = 20
  and 50; SDs are pooled over splits as root mean squares. The decision rules use
  the larger MDE of the two predictor pairs (D4, D7).
Correlations are computed on pairs where the pseudo-test STAM and all
predictors are defined. P4: no analytic MDE (needs unc-31 responses).

    python scripts/run_job.py -- scripts/phase2/sesoi_power.py --seed 0

Outputs: results/prereg/sesoi.json and results/prereg/power.json (frozen: never
overwritten with different content) and copies in WORM_RUN_DIR.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import pickle
import shutil
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from src import compute  # noqa: E402

compute.setup()

import numpy as np  # noqa: E402
from scipy.stats import norm  # noqa: E402

from src.config import RESULTS_DIR, run_dir, set_seed  # noqa: E402
from src.data.celegans import creamer  # noqa: E402
from src.evaluation import power as pw  # noqa: E402
from src.evaluation import stam  # noqa: E402

N_SPLITS = 100
N_PSEUDO_TEST = 30
N_BOOT = 1000
BOOT_CHUNK = 125
N_PERM = 20
SUBSETS = ("ALL", "NOWIRE", "NODIRECT", "NOWIRE3")
PRIMARY = {"P1": "ALL", "P2": "NOWIRE", "P3": "NOWIRE"}
S_VALUES = (20, 50)


def _write_frozen(obj: dict, name: str) -> Path:
    path = RESULTS_DIR / "prereg" / name
    if path.exists():
        if json.loads(path.read_text()) != json.loads(json.dumps(obj)):
            raise SystemExit(f"{path} exists with different content: frozen files are never overwritten")
    else:
        path.write_text(json.dumps(obj, indent=1) + "\n")
    shutil.copy(path, run_dir() / name)
    return path


def released_stam(neurons: list[str], flat_idx: np.ndarray) -> np.ndarray:
    """STAM of Creamer's released connectome-constrained model on our pairs (NaN where it lacks a neuron)."""
    cm = creamer.creamer_modules()
    with open(creamer.CODE_DIR / "models" / "connectome_constrained.pkl", "rb") as fh:
        model = pickle.load(fh)
    irms = cm.lgu.calculate_irms(model, window=stam.WINDOW_S)  # [responding, stimulated]
    ids = [str(c) for c in model.cell_ids]
    n = len(neurons)
    out = np.full((n, n), np.nan)
    pos = [ids.index(x) if x in ids else -1 for x in neurons]
    for a in range(n):
        for b in range(n):
            if a != b and pos[a] >= 0 and pos[b] >= 0:
                out[a, b] = irms[pos[a], pos[b]]
    return out.reshape(-1)[flat_idx]


def _stam_batch(w: np.ndarray, sums2d: np.ndarray, cnts2d: np.ndarray, w1: int) -> np.ndarray:
    """STAMs (batch x P) for animal weights w (batch x animals); sums2d: (animals, w1 * P)."""
    num = w @ sums2d
    den = w @ cnts2d
    with np.errstate(invalid="ignore", divide="ignore"):
        mean = np.where(den > 0, num / den, np.nan)
    return mean.reshape(w.shape[0], w1, -1).sum(axis=1)


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--seed", type=int, default=0, help="split / bootstrap seed (preregistered: 0)")
    ap.add_argument("--trial-splits", type=int, default=0,
                    help="engineering trial with fewer splits: results go to WORM_RUN_DIR only, nothing is frozen")
    args = ap.parse_args()
    global N_SPLITS
    if args.trial_splits:
        N_SPLITS = args.trial_splits
    set_seed(args.seed)

    frozen_subsets = json.loads((RESULTS_DIR / "prereg" / "subsets.json").read_text())
    d = creamer.training_data_cached()
    neurons = [str(c) for c in d["cell_ids"]]
    assert neurons == frozen_subsets["neurons"]
    n = len(neurons)
    ix = {x: k for k, x in enumerate(neurons)}
    # flat indices [responding * n + stimulated] of ALL; other subsets as positions within ALL
    all_pairs = frozen_subsets["subsets"]["ALL"]["pairs"]
    flat = np.array([ix[r] * n + ix[s] for s, r in all_pairs])
    pos = {x: k for k, x in enumerate(flat)}
    cols = {k: np.array([pos[ix[r] * n + ix[s]] for s, r in frozen_subsets["subsets"][k]["pairs"]])
            for k in SUBSETS}
    P = len(flat)

    w0, w1 = stam.window_samples(creamer.SAMPLE_RATE)
    na = len(d["emissions"])
    sums = np.zeros((na, w1, P))
    cnts = np.zeros((na, w1, P))
    for a in range(na):
        s = stam.animal_sums(d["emissions"][a], d["inputs"][a], w0, w1)
        sums[a] = s.sums.reshape(w1, -1)[:, flat]
        cnts[a] = s.counts.reshape(w1, -1)[:, flat]
    sums2d = sums.reshape(na, -1)
    cnts2d = cnts.reshape(na, -1)
    del sums, cnts

    rel = released_stam(neurons, flat)

    rng = np.random.default_rng(args.seed)
    splits = [rng.permutation(na) for _ in range(N_SPLITS)]
    rec = {k: {"r_rep": [], "sd_boot_pre": [], "sd_boot_alt": [], "sd_shuf_pre": [], "sd_shuf_alt": [],
               "r_i": [], "r_ii": [], "r_half": [], "n_pairs_used": []} for k in SUBSETS}
    for si, perm in enumerate(splits):
        tr50, te30 = perm[:na - N_PSEUDO_TEST], perm[na - N_PSEUDO_TEST:]
        srng = np.random.default_rng(np.random.SeedSequence(args.seed, spawn_key=(si,)))
        halves = srng.permutation(tr50)
        ha, hb = halves[: len(halves) // 2], halves[len(halves) // 2:]

        def ind(idx):
            w = np.zeros((1, na))
            w[0, idx] = 1
            return w

        m30 = _stam_batch(ind(te30), sums2d, cnts2d, w1)[0]
        p_i = _stam_batch(ind(tr50), sums2d, cnts2d, w1)[0]
        p_a = _stam_batch(ind(ha), sums2d, cnts2d, w1)[0]
        p_b = _stam_batch(ind(hb), sums2d, cnts2d, w1)[0]
        boot = []
        for c0 in range(0, N_BOOT, BOOT_CHUNK):
            wb = np.zeros((BOOT_CHUNK, na))
            wb[:, te30] = srng.multinomial(N_PSEUDO_TEST, np.full(N_PSEUDO_TEST, 1 / N_PSEUDO_TEST), size=BOOT_CHUNK)
            boot.append(_stam_batch(wb, sums2d, cnts2d, w1))
        boot = np.concatenate(boot)
        for k in SUBSETS:
            c = cols[k]
            rec[k]["r_rep"].append(stam.nan_corr(m30[c], p_i[c]))
            common = ~np.isnan(p_i[c]) & ~np.isnan(rel[c]) & ~np.isnan(p_a[c]) & ~np.isnan(p_b[c]) & ~np.isnan(m30[c])
            cc = c[common]
            rec[k]["n_pairs_used"].append(int(common.sum()))
            yb = boot[:, cc]
            r_i = stam.masked_corr_rows(yb, p_i[cc])
            r_ii = stam.masked_corr_rows(yb, rel[cc])
            r_a = stam.masked_corr_rows(yb, p_a[cc])
            r_b = stam.masked_corr_rows(yb, p_b[cc])
            rec[k]["sd_boot_pre"].append(float(np.nanstd(r_i - r_ii, ddof=1)))
            rec[k]["sd_boot_alt"].append(float(np.nanstd(r_a - r_b, ddof=1)))
            rec[k]["r_i"].append(stam.nan_corr(m30[cc], p_i[cc]))
            rec[k]["r_ii"].append(stam.nan_corr(m30[cc], rel[cc]))
            rec[k]["r_half"].append(stam.nan_corr(m30[cc], p_a[cc]))
            perm_pre = [stam.nan_corr(m30[cc], srng.permutation(rel[cc])) for _ in range(N_PERM)]
            perm_alt = [stam.nan_corr(m30[cc], srng.permutation(p_i[cc])) for _ in range(N_PERM)]
            rec[k]["sd_shuf_pre"].append(float(np.std(perm_pre, ddof=1)))
            rec[k]["sd_shuf_alt"].append(float(np.std(perm_alt, ddof=1)))
        print(f"split {si + 1}/{N_SPLITS}: r_rep(ALL) = {rec['ALL']['r_rep'][-1]:.4f}", flush=True)

    r_rep = {k: float(np.mean(v["r_rep"])) for k, v in rec.items()}
    sesoi = {
        "definition": "SESOI = 0.1 x r_rep_train(subset); r_rep_train = mean over 100 random 50/30 splits (seed 0) of "
                      "the 80 WT training animals of corr(STAM_50, STAM_30) over the subset's pairs; P4 SESOI = 0.10",
        "seed": args.seed, "n_splits": N_SPLITS,
        "r_rep_train": {k: r_rep[k] for k in ("ALL", "NOWIRE")},
        "r_rep_train_sd_over_splits": {k: float(np.std(rec[k]["r_rep"], ddof=1)) for k in ("ALL", "NOWIRE")},
        "SESOI": {"P1": 0.1 * r_rep["ALL"], "P2": 0.1 * r_rep["NOWIRE"], "P3": 0.1 * r_rep["NOWIRE"], "P4": 0.10},
        "exploratory_r_rep_train": {k: r_rep[k] for k in ("NODIRECT", "NOWIRE3")},
        "subsets_json_sha256": hashlib.sha256((RESULTS_DIR / "prereg" / "subsets.json").read_bytes()).hexdigest(),
    }
    z = float(norm.ppf(1 - pw.ALPHA_WORST_HOLM) + norm.ppf(pw.POWER))
    tests = {}
    for t, k in PRIMARY.items():
        v = rec[k]
        sd = {name: pw.rms(v[name]) for name in ("sd_boot_pre", "sd_boot_alt", "sd_shuf_pre", "sd_shuf_alt")}
        entry = {"subset": k, "SESOI": sesoi["SESOI"][t], "r_rep_train": r_rep[k], **sd,
                 "mean_r_predictor_i": float(np.mean(v["r_i"])), "mean_r_released_model": float(np.mean(v["r_ii"])),
                 "mean_r_half_predictor": float(np.mean(v["r_half"])),
                 "pairs_used_mean": float(np.mean(v["n_pairs_used"]))}
        for S_ in S_VALUES:
            m_pre = pw.mde(sd["sd_boot_pre"], sd["sd_shuf_pre"], S_)
            m_alt = pw.mde(sd["sd_boot_alt"], sd["sd_shuf_alt"], S_)
            m = max(m_pre, m_alt)
            ratio = m / sesoi["SESOI"][t]
            entry[f"S{S_}"] = {
                "MDE_preregistered_pair": m_pre, "MDE_released_model_free_pair": m_alt, "MDE_used": m,
                "MDE_over_SESOI": ratio, "MDE_over_r_rep_train": m / r_rep[k],
                "analytic_classification": ("adequate (MDE <= SESOI)" if ratio <= 1 else
                                            "limited power (SESOI < MDE <= 2 SESOI)" if ratio <= 2 else
                                            "underpowered (MDE > 2 SESOI)"),
            }
        tests[t] = entry
    power = {
        "definition": "Section 6a; pairs of predictors and pooling as in scripts/phase2/sesoi_power.py (D4, D7)",
        "z_sum": z, "alpha_one_sided_worst_holm": pw.ALPHA_WORST_HOLM, "power": pw.POWER,
        "n_splits": N_SPLITS, "n_boot_per_split": N_BOOT, "n_perm": N_PERM, "seed": args.seed,
        "n_training_animals": na, "n_pseudo_test": N_PSEUDO_TEST,
        "tests": tests,
        "P4": "no analytic MDE (needs unc-31 responses); power from the simulated controls (6b)",
        "exploratory_subsets": {k: {"r_rep_train": r_rep[k], "sd_boot_alt": pw.rms(rec[k]["sd_boot_alt"]),
                                    "sd_shuf_alt": pw.rms(rec[k]["sd_shuf_alt"])} for k in ("NODIRECT", "NOWIRE3")},
    }
    if args.trial_splits:
        (run_dir() / "sesoi_trial.json").write_text(json.dumps(sesoi, indent=1) + "\n")
        (run_dir() / "power_trial.json").write_text(json.dumps(power, indent=1) + "\n")
        p1 = p2 = run_dir()
    else:
        p1 = _write_frozen(sesoi, "sesoi.json")
        p2 = _write_frozen(power, "power.json")
    (run_dir() / "per_split.json").write_text(json.dumps(rec, indent=1) + "\n")
    print(json.dumps({"sesoi": sesoi["SESOI"], "r_rep_train": sesoi["r_rep_train"],
                      "MDE": {t: {S_: round(v[f"S{S_}"]["MDE_used"], 4) for S_ in S_VALUES} for t, v in tests.items()},
                      "MDE/SESOI": {t: {S_: round(v[f"S{S_}"]["MDE_over_SESOI"], 2) for S_ in S_VALUES}
                                    for t, v in tests.items()}}, indent=1))
    print("wrote", p1, p2)


if __name__ == "__main__":
    main()
