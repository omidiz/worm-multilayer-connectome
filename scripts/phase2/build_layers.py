"""Phase 2 step 4: static multilayer network on the model's neuron set, and shuffled layers.

Builds (preregistration Section 4):
- the wired M0 mask (Creamer's connectome, chemical | gap | diagonal);
- EleganSign sign constraints (chemical edges with a +/- prediction and no gap
  junction) and S sign shuffles (signs permuted across constrained entries);
- per-couple peptide matrices M_c for short / mid / long range and per-couple
  monoamine matrices (Pereira senders, as Ripoll-Sanchez; and the Wang 2024
  variant for M3w), restricted to off-diagonal pairs outside the wired mask;
- S shuffled draws of every wireless layer with the preregistered order of
  operations (permute -> range mask -> remove wired -> +-5% density check),
  seeds 1000 + s (with a fixed per-layer key; see src/network/shuffles.py).

Checks: on all 302 neurons, the construction reproduces the published
Ripoll-Sanchez per-couple peptide matrices (each range) and the monoamine
aggregate exactly. Reports the number of gains kept per layer, the acceptance
rate of the shuffles, empty couples per draw, in/out-degree correlation of each
draw with the real layer, and the number of free parameters of every model.

    python scripts/run_job.py -- scripts/phase2/build_layers.py --seed 0 --draws 50

Outputs (WORM_RUN_DIR): layers.json, layers.md; large/layers_real.npz (not committed).
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from src import compute  # noqa: E402

compute.setup()

import numpy as np  # noqa: E402

from src.config import run_dir, set_seed  # noqa: E402
from src.data.celegans import names, ripoll  # noqa: E402
from src.data.celegans.layers import build_inputs  # noqa: E402
from src.network import layers as L  # noqa: E402
from src.network import shuffles as S  # noqa: E402

INPUT_LAGS = 45  # Creamer's paper configuration
# per-layer keys of the shuffle random streams (draw s: SeedSequence(1000 + s, spawn_key=(key,)))
LAYER_KEYS = {"peptide": 1, "monoamine": 2, "monoamine_wang": 3, "sign": 4}
WIRELESS = {  # null layer name -> (inputs attribute, range)
    "peptide_short": ("peptide", "short"),
    "peptide_mid": ("peptide", "mid"),
    "peptide_long": ("peptide", "long"),
    "monoamine": ("monoamine", None),
    "monoamine_wang": ("monoamine_wang", None),
}

_STATE: dict = {}


def _published_checks() -> dict:
    """Construction on all 302 neurons vs the published files (no wired removal)."""
    full = build_inputs(list(names.neurons_302()))
    p = full.peptide
    out = {}
    for rng in ripoll.RANGES:
        m = L.couple_matrices(p.sender_expr, p.receiver_expr, p.couples, full.range_masks[rng], None)
        out[f"peptide_{rng}_equals_published_per_couple"] = bool(np.array_equal(m, ripoll.peptide_couple_matrices(rng)))
    mo = full.monoamine
    m = L.couple_matrices(mo.sender_expr, mo.receiver_expr, mo.couples, None, None)
    out["monoamine_sum_equals_published_aggregate"] = bool(np.array_equal(m.sum(0), ripoll.monoamine_aggregate()))
    return out


def _real_layers(inp, wired) -> dict[str, L.CoupleLayer]:
    out = {}
    for name, (attr, rng) in WIRELESS.items():
        ci = getattr(inp, attr)
        mask = inp.range_masks[rng] if rng else None
        out[name] = L.CoupleLayer(name, ci.couples, L.couple_matrices(ci.sender_expr, ci.receiver_expr, ci.couples,
                                                                      mask, wired), ci.labels)
    return out


def _draw(task: tuple[str, int]) -> dict:
    """One shuffled draw (worker): summary only."""
    name, s = task
    _ensure_state()
    inp, wired, real = _STATE["inp"], _STATE["wired"], _STATE["real"]
    if name == "sign":
        b = L.sign_bounds(inp.chem, inp.gap, inp.predicted_sign)
        sh = L.shuffle_signs(b, S.draw_rng(s, LAYER_KEYS["sign"]))
        return {"layer": name, "draw": s, "attempts": 1, "n_plus": int((sh > 0).sum()), "n_minus": int((sh < 0).sum()),
                "same_as_real_frac": float((sh[b != 0] == b[b != 0]).mean())}
    attr, rng = WIRELESS[name]
    ci = getattr(inp, attr)
    lay = real[name]
    couples = [c for c, k in zip(lay.couples, lay.kept) if k]
    d = S.shuffle_layer(ci.sender_expr, ci.receiver_expr, couples, inp.range_masks[rng] if rng else None, wired,
                        lay.nnz, S.draw_rng(s, LAYER_KEYS[attr]))
    union = d.matrices.any(axis=0)
    # per-gene counts after permutation equal the real ones by construction; checked here explicitly
    ok_counts = bool(np.array_equal(ci.sender_expr[d.sender_perm].sum(0), ci.sender_expr.sum(0))
                     and np.array_equal(ci.receiver_expr[d.receiver_perm].sum(0), ci.receiver_expr.sum(0)))
    return {"layer": name, "draw": s, "attempts": d.attempts, "nnz": d.nnz, "nnz_ratio": d.nnz / lay.nnz,
            "empty_couples": d.empty_couples, "gene_counts_kept": ok_counts,
            "wired_pairs_zero": bool(not (union & wired).any()),
            "degree_corr": L.degree_correlation(lay.union, union)}


def _ensure_state() -> None:
    """Inputs and real layers, built once per process (workers are spawned and start empty)."""
    if not _STATE:
        inp = build_inputs()
        wired = L.wired_mask(inp.chem, inp.gap)
        _STATE.update({"inp": inp, "wired": wired, "real": _real_layers(inp, wired)})


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--seed", type=int, default=0, help="recorded; shuffle seeds are 1000 + draw (preregistered)")
    ap.add_argument("--draws", type=int, default=50, help="shuffled draws per null layer (report only)")
    args = ap.parse_args()
    set_seed(args.seed)

    _ensure_state()
    inp, wired, real = _STATE["inp"], _STATE["wired"], _STATE["real"]
    n = len(inp.neurons)
    bounds = L.sign_bounds(inp.chem, inp.gap, inp.predicted_sign)

    tasks = [(name, s) for name in [*WIRELESS, "sign"] for s in range(args.draws)]
    draws = compute.parallel_map(_draw, tasks)  # results do not depend on the number of workers

    off = n * (n - 1)
    chem_off = (inp.chem > 0) & ~np.eye(n, dtype=bool)
    res = {
        "neurons": inp.neurons,
        "n": n,
        "published_checks": _published_checks(),
        "wired": {
            "mask_nonzero_incl_diagonal": int(wired.sum()),
            "chemical_offdiag": int(chem_off.sum()),
            "gap_pairs_offdiag_directed": int((((inp.gap > 0) | (inp.gap.T > 0)) & ~np.eye(n, dtype=bool)).sum()),
            "range_mask_coverage": {k: float(v.mean()) for k, v in inp.range_masks.items()},
            "mid_equals_long_on_model_set": bool(np.array_equal(inp.range_masks["mid"], inp.range_masks["long"])),
        },
        "signs": {
            "constrained": int((bounds != 0).sum()), "plus": int((bounds > 0).sum()), "minus": int((bounds < 0).sum()),
            "chemical_offdiag": int(chem_off.sum()),
            "chemical_with_gap": int((chem_off & ((inp.gap > 0) | (inp.gap.T > 0))).sum()),
        },
        "layers": {},
        "shuffles": {},
    }
    for name, lay in real.items():
        res["layers"][name] = {
            "couples": len(lay.couples), "gains_kept": lay.n_gains,
            "dropped_couples": [lab for lab, k in zip(lay.labels, lay.kept) if not k],
            "nnz": lay.nnz, "density_offdiag": lay.nnz / off,
            "per_couple_nnz": {lab: int(m.sum()) for lab, m in zip(lay.labels, lay.matrices)},
        }
    for name in [*WIRELESS, "sign"]:
        ds = [d for d in draws if d["layer"] == name]
        att = np.array([d["attempts"] for d in ds])
        entry = {"draws": len(ds), "attempts_total": int(att.sum()), "acceptance_rate": float(len(ds) / att.sum()),
                 "attempts_max": int(att.max())}
        if name != "sign":
            entry.update({
                "nnz_ratio_range": [float(min(d["nnz_ratio"] for d in ds)), float(max(d["nnz_ratio"] for d in ds))],
                "empty_couples_mean": float(np.mean([d["empty_couples"] for d in ds])),
                "empty_couples_max": int(max(d["empty_couples"] for d in ds)),
                "gene_counts_kept_all": all(d["gene_counts_kept"] for d in ds),
                "wired_pairs_zero_all": all(d["wired_pairs_zero"] for d in ds),
                "degree_corr_in_mean": float(np.nanmean([d["degree_corr"]["in"] for d in ds])),
                "degree_corr_out_mean": float(np.nanmean([d["degree_corr"]["out"] for d in ds])),
            })
        else:
            entry["same_sign_as_real_frac_mean"] = float(np.mean([d["same_as_real_frac"] for d in ds]))
        res["shuffles"][name] = entry

    # free parameters (preregistration Section 4)
    mask_n = int(wired.sum())
    base = mask_n + INPUT_LAGS * n + n + n
    g = {k: res["layers"][k]["gains_kept"] for k in WIRELESS}
    res["free_parameters"] = {
        "M0": base, "M1": base, "M1-shuf": base,
        "M2s": base + g["peptide_short"], "M2m": base + g["peptide_mid"], "M2l": base + g["peptide_long"],
        "M3": base + g["peptide_short"] + g["monoamine"], "MA1": base + g["monoamine"],
        "M3w": base + g["peptide_short"] + g["monoamine_wang"],
        "note": "shuffled models: as their real model (gains of couples left empty in a draw are fixed at 0 and "
                "not counted; per-draw counts in shuffles.empty_couples); M1 also has "
                f"{res['signs']['constrained']} sign-constrained entries",
        "components": {"mask_entries": mask_n, "input_weights": INPUT_LAGS * n, "Q": n, "R": n},
    }

    out = run_dir()
    (out / "layers.json").write_text(json.dumps(res, indent=1) + "\n")
    large = out / "large"
    large.mkdir(exist_ok=True)
    np.savez_compressed(large / "layers_real.npz", neurons=np.array(inp.neurons), wired=wired, sign_bounds=bounds,
                        **{f"M_{k}": v.matrices for k, v in real.items()})
    write_md(res, out / "layers.md")
    print((out / "layers.md").read_text())


def write_md(res: dict, path: Path) -> None:
    Lr = ["# Static layers on the model's neuron set", "", f"Neurons: {res['n']}.", "",
          f"Published-file checks (302 neurons): {res['published_checks']}", "",
          f"Wired: {res['wired']}", "", f"Signs: {res['signs']}", "",
          "| Layer | couples | gains kept | non-zero entries | density | dropped couples |", "|---|---|---|---|---|---|"]
    for k, v in res["layers"].items():
        Lr.append(f"| {k} | {v['couples']} | {v['gains_kept']} | {v['nnz']} | {v['density_offdiag']:.4f} | "
                  f"{', '.join(v['dropped_couples'])} |")
    Lr += ["", "| Null layer | draws | acceptance rate | max attempts | nnz ratio | empty couples (mean / max) | "
           "degree corr in / out |", "|---|---|---|---|---|---|---|"]
    for k, v in res["shuffles"].items():
        if k == "sign":
            Lr.append(f"| sign | {v['draws']} | 1 | 1 | — | — | same sign as real: {v['same_sign_as_real_frac_mean']:.2f} |")
        else:
            Lr.append(f"| {k} | {v['draws']} | {v['acceptance_rate']:.3f} | {v['attempts_max']} | "
                      f"{v['nnz_ratio_range'][0]:.3f}–{v['nnz_ratio_range'][1]:.3f} | "
                      f"{v['empty_couples_mean']:.2f} / {v['empty_couples_max']} | "
                      f"{v['degree_corr_in_mean']:.2f} / {v['degree_corr_out_mean']:.2f} |")
    Lr += ["", "Free parameters: " + ", ".join(f"{k} {v}" for k, v in res["free_parameters"].items()
                                              if isinstance(v, int)), ""]
    path.write_text("\n".join(Lr) + "\n")


if __name__ == "__main__":
    main()
