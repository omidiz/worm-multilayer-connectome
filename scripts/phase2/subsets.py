"""Phase 2 step 5a: target subsets ALL and NOWIRE (frozen before any fit).

ALL = ordered pairs (stimulated j -> responding i, i != j, both in the model's
neuron set) with a measured STAM in the 30 held-out WT test animals; NOWIRE =
pairs of ALL with no wired path of length <= 2 (preregistration Section 2).
Exploratory sensitivity subsets: NODIRECT (<= 1) and NOWIRE3 (<= 3).

Only test-animal **metadata** are read (missing-data masks, stimulation frames
and neurons, neuron labels; ``creamer.surrogate_aligned``), never responses. A
pair is "measured" if Creamer's STAM would be defined from the missing-data
pattern alone; the data-dependent NaNs of the preprocessing (failed photobleach
fit, values > 5) are unknown before unlock. How often this matters is measured
on the 80 training animals, where both versions can be computed. ALLBOTH and
UNCDIFF need unc-31 data and are computed at unlock.

    python scripts/run_job.py -- scripts/phase2/subsets.py --seed 0

Outputs: results/prereg/subsets.json (frozen; its SHA-256 is printed and
recorded in notes/deviations.md and notes/research_log.md), and a copy plus
subsets_summary.json in WORM_RUN_DIR.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import shutil
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from src import compute  # noqa: E402

compute.setup()

import numpy as np  # noqa: E402

from src.config import RESULTS_DIR, run_dir, set_seed  # noqa: E402
from src.data.celegans import creamer  # noqa: E402
from src.data.celegans.layers import build_inputs  # noqa: E402
from src.evaluation import stam  # noqa: E402
from src.evaluation import subsets as sub  # noqa: E402
from src.network import layers as L  # noqa: E402


def _valid_and_events(names_, neurons, source):
    """Pooled validity of the STAM (all post samples have >= 1 valid value) and events per pair."""
    w0, w1 = stam.window_samples(creamer.SAMPLE_RATE)
    n = len(neurons)
    counts = np.zeros((w1, n, n), np.int64)
    ev_pair = np.zeros((n, n), np.int64)  # events of j in which i had >= 1 valid post sample
    ev = np.zeros(n, np.int64)
    for k, name in enumerate(names_):
        e, i = source(k, name)
        a = stam.animal_sums(e, i, w0, w1)
        counts += a.counts
        ev += a.events
        ev_pair += _events_with_data(e, i, w0, w1)
    valid = (counts > 0).all(axis=0)
    np.fill_diagonal(valid, False)
    return valid, ev_pair, ev


def _events_with_data(e, i, w0, w1):
    T, n = e.shape
    out = np.zeros((n, n), np.int64)
    for t, j in zip(*np.where(i == 1)):
        if t - w0 >= 0 and w1 + t < T:
            clip = e[t - w0:t + w1]
            ok_base = ~np.isnan(clip[:w0]).all(axis=0)
            ok_post = ~np.isnan(clip[w0:]).all(axis=0)
            out[:, j] += ok_base & ok_post
    return out


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--seed", type=int, default=0, help="unused (deterministic); recorded for the run")
    args = ap.parse_args()
    set_seed(args.seed)

    inp = build_inputs()
    neurons = inp.neurons
    adj = L.wired_adjacency(inp.chem, inp.gap)
    train, test = creamer.train_test_names()

    # test animals: metadata only
    valid_test, ev_pair_test, ev_test = _valid_and_events(
        test, neurons, lambda k, name: creamer.surrogate_aligned(name, neurons))

    # training animals: surrogate vs real preprocessed data (how good is the metadata-only definition?)
    d = creamer.training_data_cached()
    assert [str(c) for c in d["cell_ids"]] == neurons
    valid_tr_sur, _, _ = _valid_and_events(train, neurons, lambda k, name: creamer.surrogate_aligned(name, neurons))
    valid_tr_real, _, _ = _valid_and_events(train, neurons, lambda k, name: (d["emissions"][k], d["inputs"][k]))

    masks = {
        "ALL": valid_test,
        "NOWIRE": valid_test & sub.no_wire_mask(adj, 2),
        "NODIRECT": valid_test & sub.no_wire_mask(adj, 1),
        "NOWIRE3": valid_test & sub.no_wire_mask(adj, 3),
    }
    pairs = {k: sub.pair_list(v, neurons) for k, v in masks.items()}
    frozen = {
        "description": "Preregistered target subsets (Section 2), frozen before any fit. Pairs are "
                       "[stimulated, responding]. ALL and NOWIRE are preregistered; NODIRECT and NOWIRE3 are "
                       "exploratory. Defined from WT test-animal metadata only (missing-data masks and "
                       "stimulation events; no responses). ALLBOTH and UNCDIFF are computed at unlock.",
        "neurons": neurons,
        "test_recordings": sorted(test),
        "window_s": list(stam.WINDOW_S),
        "wired_graph": "Creamer connectome (4 NemaNode files, OR), chemical directed, gap both directions",
        "subsets": {k: {"n_pairs": len(v), "pairs": v, "status": "preregistered" if k in ("ALL", "NOWIRE")
                        else "exploratory"} for k, v in pairs.items()},
    }
    out_path = RESULTS_DIR / "prereg" / "subsets.json"
    if out_path.exists():
        old = json.loads(out_path.read_text())
        if old["subsets"] != frozen["subsets"] or old["neurons"] != frozen["neurons"]:
            raise SystemExit(f"{out_path} exists with different content: frozen files are never overwritten")
    else:
        out_path.parent.mkdir(parents=True, exist_ok=True)
        out_path.write_text(json.dumps(frozen, indent=1) + "\n")
    sha = hashlib.sha256(out_path.read_bytes()).hexdigest()

    stim_neurons = int((ev_test > 0).sum())
    ep = ev_pair_test[valid_test]
    summary = {
        "subsets_json_sha256": sha,
        "sizes": {k: len(v) for k, v in pairs.items()},
        "model_neurons": len(neurons),
        "test_animals": len(test),
        "stimulated_neurons_in_test": stim_neurons,
        "events_per_pair_ALL": {"min": int(ep.min()), "median": float(np.median(ep)), "mean": float(ep.mean()),
                                "max": int(ep.max()), "frac_with_1": float((ep == 1).mean()),
                                "frac_with_ge3": float((ep >= 3).mean())},
        "metadata_definition_on_training_animals": {
            "pairs_valid_surrogate": int(valid_tr_sur.sum()),
            "pairs_valid_real": int(valid_tr_real.sum()),
            "surrogate_only": int((valid_tr_sur & ~valid_tr_real).sum()),
            "real_only": int((valid_tr_real & ~valid_tr_sur).sum()),
        },
        "ALLBOTH_UNCDIFF": "computed at unlock (need unc-31 data; deviation D3)",
    }
    rd = run_dir()
    shutil.copy(out_path, rd / "subsets.json")
    (rd / "subsets_summary.json").write_text(json.dumps(summary, indent=1) + "\n")
    print(json.dumps(summary, indent=1))


if __name__ == "__main__":
    main()
