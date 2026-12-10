"""Preregistration v2 DRAFT, planning analysis (training animals only, no fits): predictive-LL scale and power bounds.

Not a preregistered analysis of v1; it informs the v2 draft
(``notes/prereg_v2_draft.md``). It reads the response traces of the 80 WT
TRAINING animals only (the loaders refuse test animals; no unc-31 data) and
Creamer et al.'s three released models (connectome-constrained, fully
connected, shuffled-mask). Their training animals are unknown (deviation D4):
probably most of our 80 training animals were in their training set, so every
log-likelihood below is (partly) IN-SAMPLE for the released models. No model is
fitted here.

Per animal and model: one-step-ahead Kalman-filter predictive log-likelihood of
the observed entries (``src/evaluation/predictive_ll.py``), steps t >= 60
(30 s burn-in), divided by the number of observed values (nats per observed
value). Held-out conventions = Creamer's defaults for a new animal: emissions
offset = per-neuron nanmean of the animal (``estimate_emissions_offset``),
initial mean 0, initial covariance I.

Paired per-animal differences:
  wire = connectome-constrained - shuffled-mask   (real wiring vs shuffled wiring)
  full = fully-connected - connectome-constrained (adding dense off-mask weights)

Outputs (WORM_RUN_DIR): v2_power_released.json, v2_power_released.md
  * mean, SD, fraction > 0 of each difference over the 80 animals;
  * SD_boot of the mean difference over 30 pseudo-test animals (100 random
    30-animal subsets of the 80, seed; B = 1000 bootstrap resamples each; RMS
    over subsets);
  * provisional SESOI = 0.1 x mean(wire) and the MDE / power at that SESOI
    under three noise assumptions (see the .md output);
  * convergence of the released fits: EM iteration at which 90 / 99 / 99.9 %
    of the logged training-LL improvement was reached.

    python scripts/run_job.py -- scripts/phase2/v2_power_released.py --seed 0
"""

from __future__ import annotations

import argparse
import json
import pickle
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from src import compute  # noqa: E402

compute.setup()

import numpy as np  # noqa: E402
from scipy.stats import norm  # noqa: E402

from src.config import run_dir, set_seed  # noqa: E402
from src.data.celegans import creamer  # noqa: E402
from src.evaluation.predictive_ll import filter_predictive_ll  # noqa: E402
from src.models.lgssm_fast import lagged_sparse  # noqa: E402

MODELS = ("connectome_constrained", "shuffled_constrained", "fully_connected")
BURN_IN = 60  # samples (30 s at 2 Hz)
N_SPLITS = 100
N_PSEUDO_TEST = 30
N_BOOT = 1000
Z = norm.ppf(1 - 0.0125) + norm.ppf(0.80)  # one-sided worst-case Holm level of 4 tests, 80% power


def load_model(name):
    creamer.creamer_modules()  # Creamer's classes must be importable to unpickle
    with open(creamer.CODE_DIR / "models" / f"{name}.pkl", "rb") as fh:
        return pickle.load(fh)


def training_aligned(cell_ids: list[str]) -> tuple[list[str], list[np.ndarray], list[np.ndarray]]:
    cm = creamer.creamer_modules()
    train = creamer.train_test_names()[0]
    recs = [creamer.remove_black_list(creamer.preprocessed(n)) for n in train]  # training animals only
    em, inp, _ = cm.lu.align_data_cell_ids([r["emissions"] for r in recs], [r["inputs"] for r in recs],
                                           [r["cell_ids"] for r in recs], cell_ids_unique=list(cell_ids))
    return train, em, inp


def model_ll(m, em, inp, device):
    n = m.dynamics_dim
    A = np.asarray(m.dynamics_weights)[:, :n]
    Bw = np.asarray(m.dynamics_input_weights)
    drives = [np.asarray(lagged_sparse(u, m.dynamics_input_lags) @ Bw.T) for u in inp]
    offsets = m.estimate_emissions_offset(em)
    res = filter_predictive_ll(A, np.asarray(m.dynamics_cov)[:n, :n], np.diag(m.emissions_cov), em, drives,
                               offsets, [np.zeros(n)] * len(em), [np.eye(n)] * len(em), burn_in=BURN_IN,
                               epsilon=m.epsilon, device=device)
    return res


def convergence(m) -> dict:
    ll = np.asarray(m.log_likelihood, dtype=float)
    total = ll[-1] - ll[0]
    out = {"em_steps_logged": int(len(ll)), "ll_first": float(ll[0]), "ll_last": float(ll[-1])}
    for q in (0.9, 0.99, 0.999):
        out[f"iter_reach_{q}"] = int(np.argmax(ll - ll[0] >= q * total)) + 1 if total > 0 else None
    out["gain_last_10_iters"] = float(ll[-1] - ll[-11]) if len(ll) > 10 else None
    return out


def summarise(d: np.ndarray, rng: np.random.Generator) -> dict:
    sds = []
    for _ in range(N_SPLITS):
        sub = d[rng.choice(d.size, N_PSEUDO_TEST, replace=False)]
        boots = sub[rng.integers(0, N_PSEUDO_TEST, (N_BOOT, N_PSEUDO_TEST))].mean(1)
        sds.append(boots.std(ddof=1))
    sd_boot = float(np.sqrt(np.mean(np.square(sds))))
    return {"mean": float(d.mean()), "sd": float(d.std(ddof=1)), "frac_positive": float(np.mean(d > 0)),
            "standardised_effect": float(d.mean() / d.std(ddof=1)), "sd_boot_mean_30": sd_boot,
            "mde_30_no_shuffle_term": float(Z * sd_boot)}


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--seed", type=int, default=0)
    ap.add_argument("--device", default=None, help="torch device (default: GPU if available, else CPU)")
    args = ap.parse_args()
    rng = set_seed(args.seed)
    device = args.device or str(compute.torch_device())

    models = {k: load_model(k) for k in MODELS}
    ids = list(models[MODELS[0]].cell_ids)
    assert all(list(m.cell_ids) == ids for m in models.values()), "released models differ in neuron set"
    train, em, inp = training_aligned(ids)
    print(f"[v2-power] {len(train)} training animals aligned to the released {len(ids)} neurons; device {device}")

    per = {}
    for k, m in models.items():
        res = model_ll(m, em, inp, device)
        per[k] = np.array([r.per_value for r in res])
        print(f"[v2-power] {k}: mean LL per observed value {per[k].mean():.5f}")
    n_obs = int(sum(r.n_obs for r in res))

    diffs = {"wire": per["connectome_constrained"] - per["shuffled_constrained"],
             "full": per["fully_connected"] - per["connectome_constrained"]}
    summ = {k: summarise(v, rng) for k, v in diffs.items()}

    sesoi = 0.1 * summ["wire"]["mean"]
    bounds = {}
    if sesoi > 0:
        sdw, sdf = summ["wire"]["sd_boot_mean_30"], summ["full"]["sd_boot_mean_30"]
        cases = {
            "A_constant_noise_wire": sdw,  # a layer's per-animal noise as large as wiring vs shuffled wiring
            "A2_constant_noise_full": sdf,  # ... as large as adding dense off-mask weights
            "B_proportional_noise": 0.1 * sdw,  # noise scales with effect size (CV of the wire contrast)
        }
        for c, sd in cases.items():
            bounds[c] = {"sd_boot": sd, "mde": float(Z * sd), "mde_over_sesoi": float(Z * sd / sesoi),
                         "power_at_sesoi": float(norm.cdf(sesoi / sd - norm.ppf(1 - 0.0125)))}

    conv = {k: convergence(m) for k, m in models.items()}
    for v in conv.values():
        if v["gain_last_10_iters"] is not None:
            v["gain_last_10_iters_per_observed_value_approx"] = v["gain_last_10_iters"] / n_obs

    out = {
        "label": "prereg v2 draft planning analysis; training animals only; released models (in-sample, D4)",
        "n_animals": len(train), "n_neurons_released": len(ids), "burn_in_samples": BURN_IN,
        "n_observed_values_total": n_obs, "z_alpha_plus_z_power": float(Z),
        "per_model_mean_ll_per_value": {k: float(v.mean()) for k, v in per.items()},
        "per_animal_ll_per_value": {k: [float(x) for x in v] for k, v in per.items()},
        "animals": list(train),
        "differences": summ, "provisional_sesoi": float(sesoi), "power_bounds": bounds,
        "released_fit_convergence": conv,
    }
    rd = run_dir()
    (rd / "v2_power_released.json").write_text(json.dumps(out, indent=1) + "\n")

    lines = ["# v2 draft planning analysis: predictive LL of released models on the 80 training animals", "",
             "In-sample for the released models (D4); no fit; no test or unc-31 data.", "",
             f"Burn-in {BURN_IN} samples; nats per observed value; {len(train)} animals; {n_obs} observed values.", "",
             "| model | mean LL per observed value |", "|---|---|"]
    lines += [f"| {k} | {v.mean():.5f} |" for k, v in per.items()]
    lines += ["", "| difference | mean | SD (animals) | frac > 0 | mean/SD | SD_boot (30 animals) | MDE (S = inf) |",
              "|---|---|---|---|---|---|---|"]
    lines += [f"| {k} | {v['mean']:.5f} | {v['sd']:.5f} | {v['frac_positive']:.3f} | {v['standardised_effect']:.2f} "
              f"| {v['sd_boot_mean_30']:.5f} | {v['mde_30_no_shuffle_term']:.5f} |" for k, v in summ.items()]
    lines += ["", f"Provisional SESOI = 0.1 x mean(wire) = {sesoi:.6f}", "",
              "| noise assumption | MDE / SESOI | power at SESOI |", "|---|---|---|"]
    lines += [f"| {c} | {b['mde_over_sesoi']:.2f} | {b['power_at_sesoi']:.3f} |" for c, b in bounds.items()]
    lines += ["", "| released model | EM steps | iter to 90 % | 99 % | 99.9 % | gain last 10 iters per obs. value |",
              "|---|---|---|---|---|---|"]
    lines += [f"| {k} | {v['em_steps_logged']} | {v['iter_reach_0.9']} | {v['iter_reach_0.99']} | "
              f"{v['iter_reach_0.999']} | {v.get('gain_last_10_iters_per_observed_value_approx', float('nan')):.2e} |"
              for k, v in conv.items()]
    (rd / "v2_power_released.md").write_text("\n".join(lines) + "\n")
    print("\n".join(lines))


if __name__ == "__main__":
    main()
