"""Were Creamer's released models fitted on exactly our 80 training animals?

Phase 2, engineering check requested by the user (decision 2, "released
models"). A released model can serve as warm start M0 only if it was fitted on
the preregistered training split (``hold_out_start = 0.9``). The model files
store no animal list, only the neuron set (``cell_ids``), which Creamer's
loader derives from the training animals (neurons measured in >= 10% of them).
So we compare:

1. the exact neuron set of our training split (Creamer's own preprocessing and
   alignment code on the 80 training animals; no test-animal responses), with
2. the ``cell_ids`` of each released model.

Identical sets are necessary, not sufficient, for "same training animals";
different sets prove the animals differ. As context, the neuron set of every
other candidate split is approximated from the raw missing-data masks only
(metadata, allowed for test animals); the approximation error is measured on
our split, where the exact set is known.

    python scripts/run_job.py -- scripts/phase2/check_released_models.py --seed 0

Output (WORM_RUN_DIR): released_models.json.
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

from src.config import run_dir, set_seed  # noqa: E402
from src.data.celegans import creamer  # noqa: E402

MODELS = ("connectome_constrained", "fully_connected", "shuffled_constrained")


def _diff(a: list[str], b: list[str]) -> dict:
    sa, sb = set(a), set(b)
    return {"n_a": len(sa), "n_b": len(sb), "only_a": sorted(sa - sb), "only_b": sorted(sb - sa),
            "identical": sa == sb}


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--seed", type=int, default=0, help="unused (deterministic); recorded for the run")
    args = ap.parse_args()
    set_seed(args.seed)
    creamer.creamer_modules()

    released = {}
    for name in MODELS:
        with open(creamer.CODE_DIR / "models" / f"{name}.pkl", "rb") as fh:
            m = pickle.load(fh)
        a = np.asarray(m.dynamics_weights)[:, : m.dynamics_dim]
        released[name] = {
            "cell_ids": list(m.cell_ids),
            "n_neurons": int(m.dynamics_dim),
            "em_steps_logged": int(len(m.log_likelihood)),
            "final_log_likelihood": float(m.log_likelihood[-1]),
            "nonzero_dynamics_weights": int(np.count_nonzero(a)),
            "stores_animal_list": False,
        }

    names = creamer.recordings()
    train, test = creamer.train_test_names()
    exact = creamer.training_data(train)["cell_ids"]  # training animals only
    approx_prereg = creamer.neuron_set_from_masks(train)

    # every distinct split Creamer's load_data can produce with num_data_sets = 80
    candidates = {}
    for start_ind in range(len(names)):
        hos = start_ind / len(names)
        tr, te = creamer.split(hos, names=names)
        approx = creamer.neuron_set_from_masks(tr)
        candidates[start_ind] = {
            "hold_out_start": hos,
            "test_sorted_indices": sorted(names.index(t) for t in te),
            "approx_neuron_set_size": len(approx),
            "approx_vs_connectome_constrained": _diff(approx, released["connectome_constrained"]["cell_ids"]),
        }
    best = min(candidates.values(), key=lambda c: len(c["approx_vs_connectome_constrained"]["only_a"])
               + len(c["approx_vs_connectome_constrained"]["only_b"]))

    out = {
        "n_recordings": len(names),
        "prereg_split": {"hold_out_start": creamer.PREREG_HOLD_OUT_START, "n_train": len(train),
                         "test_sorted_indices": sorted(names.index(t) for t in test)},
        "exact_prereg_train_neurons": exact,
        "released": {k: {kk: vv for kk, vv in v.items() if kk != "cell_ids"} for k, v in released.items()},
        "released_cell_ids_identical_across_models": len({tuple(v["cell_ids"]) for v in released.values()}) == 1,
        "exact_prereg_vs_released": {k: _diff(exact, v["cell_ids"]) for k, v in released.items()},
        "mask_approximation_error_on_prereg_split": _diff(approx_prereg, exact),
        "candidate_splits_mask_approximation": candidates,
        "closest_candidate_split": best,
        "conclusion": (
            "released models were fitted on the preregistered training split: possible"
            if all(_diff(exact, v["cell_ids"])["identical"] for v in released.values())
            else "released models were NOT fitted on the preregistered training split (neuron sets differ)"
        ),
    }
    path = run_dir() / "released_models.json"
    path.write_text(json.dumps(out, indent=1) + "\n")
    print(out["conclusion"])
    for k, v in out["exact_prereg_vs_released"].items():
        print(f"  {k}: ours {v['n_a']} vs released {v['n_b']}; only ours {v['only_a']}; only released {v['only_b']}")
    e = out["mask_approximation_error_on_prereg_split"]
    print(f"  mask approximation on our split: only approx {e['only_a']}, only exact {e['only_b']}")
    b = best
    print(f"  closest split by mask approximation: start {b['hold_out_start']:.3f}, "
          f"diff {b['approx_vs_connectome_constrained']['only_a']} / {b['approx_vs_connectome_constrained']['only_b']}")
    print(f"wrote {path}")


if __name__ == "__main__":
    main()
