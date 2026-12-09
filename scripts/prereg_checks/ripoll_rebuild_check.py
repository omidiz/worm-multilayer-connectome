"""Pre-freeze feasibility check: can the published Ripoll-Sanchez et al. 2023
peptide layers be rebuilt exactly as (peptide expression x receptor expression)
masked by the anatomical range mask?

Not a result of the study; it decides how the shuffled layers can be built
(preregistration Section 4). Static layers only; no activity data.

Inputs (downloaded by hand to any folder outside the repository, not to data/):
- --figshare DIR: CSVs of figshare items 24187119 (individual NPP-GPCR networks,
  092 x SR/MR/LR, version 08062023) and 24187113 (aggregate networks).
- --repo DIR: clone of github.com/LidiaRipollSanchez/Neuropeptide-Connectome
  (commit 6689619236ba1b4681a9a77b3d918d513416336c), for
  `Scripts & data/072022_anatomical_class.csv` and the couple list.

Checks, per couple c (rows = sender A, columns = receiver B, as in the files):
1. LR_c is a binary outer product P_c R_c^T (recover P_c, R_c).
2. SR_c == LR_c * D_short and MR_c == LR_c * D_mid, where D is the range mask
   rebuilt from the anatomy table exactly as in the authors' MATLAB code
   (Obtain_local_networks / Group_local_networks).
3. Couples sharing a peptide (receptor) gene have identical P (R).
4. sum_c SR_c, MR_c, LR_c equal the published aggregates.

Usage:
    python -I scripts/prereg_checks/ripoll_rebuild_check.py --figshare F --repo R --out results.json
"""

from __future__ import annotations

import argparse
import csv
import json
import re
from pathlib import Path

import numpy as np


def read_matrix(path: Path) -> tuple[list[str], np.ndarray]:
    rows = list(csv.reader(path.open(encoding="utf-8-sig")))
    cols = [c.strip().strip("'") for c in rows[0][1:]]
    names = [r[0].strip().strip("'") for r in rows[1:]]
    assert names == cols, f"row/column names differ in {path.name}"
    return names, np.array([[float(x) for x in r[1:]] for r in rows[1:]])


def range_masks(anatomy_csv: Path, names: list[str]) -> tuple[np.ndarray, np.ndarray]:
    rows = list(csv.reader(anatomy_csv.open(encoding="utf-8-sig")))
    neurons = [r[0].strip().strip("'") for r in rows[1:]]
    assert neurons == names, "anatomy neuron order differs from network order"
    vals = np.array([[float(x) for x in r[5:]] for r in rows[1:]]) > 0  # table columns 6..46
    col = lambda c: vals[:, c - 6]  # MATLAB table column number -> boolean vector

    def block(cols):
        m = np.zeros((len(names), len(names)), bool)
        for c in cols:
            v = col(c)
            m |= np.outer(v, v)
        return m

    # short range: local networks 2:17, 27:35, 39:41 -> table columns idx + 5
    short_cols = [i + 5 for i in [*range(2, 18), *range(27, 36), *range(39, 42)]]
    d_short = block(short_cols)
    # mid range: head [6:22, 34], local network 17 (column 22), midbody [32:33, 35:40], tail [44:46]
    head = [*range(6, 23), 34]
    midbody = [32, 33, *range(35, 41)]
    tail = [44, 45, 46]

    def region(cols):
        v = np.zeros(len(names), bool)
        for c in cols:
            v |= col(c)
        return np.outer(v, v)

    d_mid = region(head) | block([22]) | region(midbody) | region(tail)
    return d_short, d_mid


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--figshare", type=Path, required=True)
    ap.add_argument("--repo", type=Path, required=True)
    ap.add_argument("--out", type=Path, required=True)
    args = ap.parse_args()

    ind = {}
    for f in args.figshare.glob("Individual_*_neuropeptide_network*_range_model.csv"):
        m = re.match(r"Individual_(SR|MR|LR)08062023_neuropeptide_network(\d{3})_", f.name)
        ind[(int(m.group(2)), m.group(1))] = f
    couples = sorted({k for k, _ in ind})
    names, _ = read_matrix(ind[(couples[0], "LR")])
    d_short, d_mid = range_masks(args.repo / "Scripts & data" / "072022_anatomical_class.csv", names)

    pairs = list(csv.reader((args.repo / "Scripts & data" /
                             "20230602_Ligand_receptors_interactions_all_EC50_explicit_500nM.csv").open(encoding="utf-8-sig")))
    header = [h.strip() for h in pairs[0]]
    gl = header.index("GeneLigand") if "GeneLigand" in header else None
    gr = header.index("GeneGPCR") if "GeneGPCR" in header else None
    couple_genes = [(r[gl].strip(), r[gr].strip()) for r in pairs[1:] if r and r[gl].strip()] if gl is not None else []

    res = {"n_couples": len(couples), "n_neurons": len(names), "couple_list_rows": len(couple_genes),
           "rank1": 0, "short_exact": 0, "mid_exact": 0, "failures": []}
    sums = {k: np.zeros((len(names), len(names))) for k in ("SR", "MR", "LR")}
    P, R = {}, {}
    for c in couples:
        mats = {k: read_matrix(ind[(c, k)])[1] for k in ("SR", "MR", "LR")}
        for k in sums:
            sums[k] += mats[k]
        lr = mats["LR"]
        p = lr.any(axis=1).astype(float)
        r = lr.any(axis=0).astype(float)
        if set(np.unique(lr)) <= {0.0, 1.0} and np.array_equal(lr, np.outer(p, r)):
            res["rank1"] += 1
        else:
            res["failures"].append({"couple": c, "check": "LR not binary outer product"})
        P[c], R[c] = p, r
        if np.array_equal(mats["SR"], lr * d_short):
            res["short_exact"] += 1
        else:
            diff = mats["SR"] != lr * d_short
            res["failures"].append({"couple": c, "check": "SR != LR*D_short",
                                    "n_diff": int(diff.sum()),
                                    "published_minus_rebuilt": float((mats["SR"] - lr * d_short).sum())})
        if np.array_equal(mats["MR"], lr * d_mid):
            res["mid_exact"] += 1
        else:
            res["failures"].append({"couple": c, "check": "MR != LR*D_mid",
                                    "n_diff": int((mats["MR"] != lr * d_mid).sum())})

    if len(couple_genes) == len(couples):
        for idx, store in ((0, P), (1, R)):
            by_gene = {}
            for c, genes in zip(couples, couple_genes):
                by_gene.setdefault(genes[idx], []).append(c)
            bad = [g for g, cs in by_gene.items() if any(not np.array_equal(store[cs[0]], store[x]) for x in cs[1:])]
            res[f"inconsistent_{'peptide' if idx == 0 else 'receptor'}_genes"] = bad
    agg_files = {"SR": "short_range", "MR": "mid_range", "LR": "long_range"}
    for k, tag in agg_files.items():
        f = args.figshare / f"08062023_neuropeptide_connectome_{tag}_model.csv"
        if f.exists():
            res[f"aggregate_{k}_equals_sum"] = bool(np.array_equal(read_matrix(f)[1], sums[k]))
    res["density_short_offdiag"] = float(((sums["SR"] > 0) & ~np.eye(len(names), dtype=bool)).sum()
                                         / (len(names) * (len(names) - 1)))
    args.out.write_text(json.dumps(res, indent=2) + "\n")
    print(json.dumps({k: v for k, v in res.items() if k != "failures"}, indent=2))
    print("failures:", len(res["failures"]), res["failures"][:5])
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
