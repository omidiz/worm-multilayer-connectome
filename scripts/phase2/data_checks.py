"""Phase 2 step 3: data checks (names, counts, coverage, monoamine network).

Static data and metadata only, plus the model's neuron set derived from the 80
preregistered WT training animals (Creamer's preprocessing). No response trace of
a WT test animal is read; the unc-31 archive is not opened.

Checks:
1. Inventory: Randi WT export (113 recordings) vs Creamer's preprocessed copy (110).
2. Neuron names: every source mapped to standard names (Creamer convention);
   unmapped labels are listed.
3. Published counts vs the files (couples, densities, EleganSign totals).
4. Peptide layer: per-couple matrices sum to the aggregates; short/mid = long x
   range mask; couple order confirmed against CeNGEN gene ids.
5. Monoamine layer: per-couple rebuild from Pereira 2015 Table 2 + the authors'
   CeNGEN threshold-4 receptor expression + the 14 couples must equal the
   published aggregate exactly; density definitions vs the paper's 0.0236.
6. Coverage of the model's neuron set by every layer source.

    python scripts/run_job.py -- scripts/phase2/data_checks.py --seed 0

Outputs (WORM_RUN_DIR): data_checks.json, data_checks.md.
"""

from __future__ import annotations

import argparse
import collections
import itertools
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from src import compute  # noqa: E402

compute.setup()

import numpy as np  # noqa: E402

from src.config import run_dir, set_seed  # noqa: E402
from src.data.celegans import cengen, creamer, elegansign, names, randi, ripoll  # noqa: E402
from src.data.celegans import transmitters as tr  # noqa: E402

# numbers quoted in the papers (text checked 2026-12-09/10; see notes/lit_review.md)
PAPER = {
    "randi_wt_animals": 113,  # Randi et al. 2023: "113 wild-type (WT)-background animals"; Fig. 2a "n = 113 animals"
    "randi_unc31_animals": 18,  # Randi et al. 2023, Extended Data Fig. 7a "n = 18 animals" (deviation D3)
    "creamer_neurons": 154,  # Creamer et al. README / released models
    "ripoll_peptide_couples": 92,
    "ripoll_monoamine_couples": 14,
    "ripoll_density_short": 0.3437,  # Ripoll-Sanchez et al. 2023, Results ("Even the conservative short-range ...")
    "ripoll_density_mid": 0.4429,
    "ripoll_density_monoamine": 0.0236,
    "ripoll_density_synaptic": 0.0251,
}


def _sorted_counter(c):
    return dict(sorted(c.items(), key=lambda kv: (-kv[1], kv[0])))


def inventory() -> dict:
    inv = randi.inventory()
    ex = {r.ds_name: r for r in inv}
    cr = set(creamer.recordings())
    only_export = sorted(set(ex) - cr)
    return {
        "randi_export_recordings": len(inv),
        "creamer_recordings": len(cr),
        "paper_wt_animals": PAPER["randi_wt_animals"],
        "only_in_export": [{"name": n, "stim_events": ex[n].n_stim, "columns": len(ex[n].labels)} for n in only_export],
        "only_in_creamer": sorted(cr - set(ex)),
        "unc31_paper_animals": PAPER["randi_unc31_animals"],
        "unc31_archive": "downloaded and checksummed only; not opened (locked until unlock)",
    }


def name_checks(model: list[str]) -> dict:
    out = {}
    # Creamer data labels (all recordings: metadata)
    raw = collections.Counter()
    for n in creamer.recordings():
        raw.update(creamer.metadata(n).cell_ids)
    std = {lab: names.standard_name(lab) for lab in raw}
    out["creamer_data"] = {
        "distinct_labels": len(raw),
        "unidentified_columns": raw.get("", 0),
        "labels_not_standard": sorted(lab for lab, s in std.items() if s is None and lab != ""),
        "labels_needing_conversion": sorted(lab for lab, s in std.items() if s is not None and s != lab),
    }
    # Randi export labels (raw, before the authors' cleaning)
    rl = collections.Counter()
    for r in randi.inventory():
        rl.update(r.labels)
    bad = {lab: c for lab, c in rl.items() if names.standard_name(lab) is None and lab != ""}
    out["randi_export"] = {
        "distinct_labels": len(rl),
        "unlabelled_columns": rl.get("", 0),
        "labels_not_standard": _sorted_counter(bad),
    }
    # Creamer anatomy (connectome) neuron list
    import pickle

    with open(creamer.CODE_DIR / "anatomical_data" / "cell_ids.pkl", "rb") as fh:
        anat_ids = [str(x) for x in pickle.load(fh)]
    out["creamer_anatomy_cell_ids"] = {
        "n": len(anat_ids),
        "not_standard": sorted(x for x in anat_ids if names.standard_name(x) != x),
        "missing_of_302": sorted(set(names.neurons_302()) - set(anat_ids)),
    }
    files = sorted((creamer.CODE_DIR / "anatomical_data" / "worm_connectomes").glob("*.csv"))
    conn_names = set()
    for f in files:
        for line in f.read_text().splitlines()[1:]:
            a, b = line.split("\t")[:2]
            conn_names.update([a, b])
    out["creamer_connectome_files"] = {
        "files": [f.name for f in files],
        "names_not_standard": sorted(x for x in conn_names if names.standard_name(x) != x),
    }
    out["model_neurons_not_standard"] = sorted(x for x in model if names.standard_name(x) != x)
    out["ripoll_pereira_wang_fenyves"] = "all names map to the 302 standard names (loaders raise otherwise)"
    return out


def peptide_checks() -> dict:
    out = {"couples": len(ripoll.peptide_couples()), "paper_couples": PAPER["ripoll_peptide_couples"]}
    lr = ripoll.peptide_couple_matrices("long")
    masks = ripoll.range_masks()
    for rng in ripoll.RANGES:
        m = ripoll.peptide_couple_matrices(rng)
        agg = ripoll.peptide_aggregate(rng)
        out[rng] = {
            "sum_equals_aggregate": bool(np.array_equal(m.sum(0), agg)),
            "equals_long_times_range_mask": bool(np.array_equal(m, lr * masks[rng][None])),
            "density_dir_08062023": round(ripoll.density_dir(agg), 4),
        }
    for rng in ("short", "mid", "long"):
        path = ripoll.REPO / "Adjacency matrices for networks" / f"01022024_neuropeptide_connectome_{rng}_range_model.csv"
        _, a = ripoll.read_square_csv(path)
        out[rng]["density_dir_01022024"] = round(ripoll.density_dir(a), 4)
    out["short"]["paper_density"] = PAPER["ripoll_density_short"]
    out["mid"]["paper_density"] = PAPER["ripoll_density_mid"]
    P, R = ripoll.peptide_expression()  # raises unless every long-range matrix is an outer product
    out["long_range_outer_products"] = True
    # couple order vs the authors' CeNGEN table (gene ids from cengen.org)
    g2w = cengen.gene_to_wormbase()
    genes, E = ripoll.cengen_threshold4()
    gi = {g: i for i, g in enumerate(genes)}
    status = collections.Counter()
    unmatched = []
    for k, c in enumerate(ripoll.peptide_couples()):
        res = []
        for lab, gene, vec in (("ligand", c.ligand, P[k]), ("receptor", c.receptor, R[k])):
            w = g2w.get(gene)
            if w is None or w not in gi:
                res.append("unmapped")
            else:
                res.append("equal" if np.array_equal(E[gi[w]], vec) else "differs")
        s = "both equal" if res == ["equal", "equal"] else ("differs" if "differs" in res else "gene id unmapped")
        status[s] += 1
        if s != "both equal":
            unmatched.append(f"{c.index:03d} {c.ligand}-{c.receptor}: {s}")
    out["couple_order_check_via_cengen_ids"] = {"counts": dict(status), "not_checked": unmatched}
    return out


def monoamine_checks() -> dict:
    agg = ripoll.monoamine_aggregate()
    genes, E = ripoll.cengen_threshold4()
    gi = {g: i for i, g in enumerate(genes)}
    g2w = cengen.gene_to_wormbase()
    couples = ripoll.monoamine_couples()

    def rebuild(release):
        mats = {}
        for c in couples:
            rec = E[gi[g2w[c.receptor]]].astype(float)
            mats[(c.ligand, c.receptor)] = np.outer(rec, release[:, tr.MONOAMINES.index(c.ligand)])
        return mats

    out = {"couples": [f"{c.ligand}:{c.receptor}" for c in couples], "paper_couples": PAPER["ripoll_monoamine_couples"]}
    variants = {
        "pereira_all_5HT": tr.pereira_monoamine_release(exclude=()),
        "pereira_without_AIM_RIH_VC4_VC5": tr.pereira_monoamine_release(),
    }
    for name, rel in variants.items():
        tot = sum(rebuild(rel).values())
        out[f"rebuild_{name}"] = {
            "equals_published": bool(np.array_equal(tot, agg)),
            "entries_differing": int((tot != agg).sum()),
            "senders": {m: [names.neurons_302()[i] for i in np.where(rel[:, k])[0]] for k, m in enumerate(tr.MONOAMINES)},
        }
    mats = rebuild(variants["pereira_without_AIM_RIH_VC4_VC5"])
    n = agg.shape[0]
    off = ~np.eye(n, dtype=bool)
    nz = agg != 0
    out["published_file"] = {
        "nonzero_entries": int(nz.sum()),
        "nonzero_offdiagonal": int((nz & off).sum()),
        "diagonal_nonzero": int(np.diag(nz).sum()),
        "density_dir_offdiag_over_N(N-1)": round(float((nz & off).sum() / (n * (n - 1))), 4),
        "all_nonzero_over_N(N-1)": round(float(nz.sum() / (n * (n - 1))), 4),
        "all_nonzero_over_N2": round(float(nz.sum() / n**2), 4),
        "max_couples_per_pair": int(agg.max()),
        "paper_density": PAPER["ripoll_density_monoamine"],
        "paper_density_as_edges": round(PAPER["ripoll_density_monoamine"] * n * (n - 1), 1),
    }
    per_ligand = collections.defaultdict(lambda: np.zeros_like(agg))
    for (lig, _), m in mats.items():
        per_ligand[lig] = per_ligand[lig] + m
    subsets = {}
    for k in range(1, 5):
        for sub in itertools.combinations(tr.MONOAMINES, k):
            t = sum(per_ligand[x] for x in sub)
            subsets["+".join(sub)] = round(ripoll.density_dir(t), 4)
    out["density_by_monoamine_subset"] = subsets
    out["per_couple_offdiag_edges"] = {f"{a}:{b}": int(((m > 0) & off).sum()) for (a, b), m in mats.items()}
    return out


def elegansign_checks() -> dict:
    pred, src, conflicts = elegansign.sign_predictions()
    import pandas as pd

    summary = pd.read_excel(elegansign.DIR / "S1_Data.xlsx", sheet_name="Summary", header=None)
    s = {str(a).strip(): b for a, b in zip(summary[0], summary[1]) if isinstance(a, str)}
    return {
        "pairs_by_source": _sorted_counter(collections.Counter(src.values())),
        "predictions": _sorted_counter(collections.Counter(pred.values())),
        "s1_rows": sum(1 for v in src.values() if v.startswith("S1")),
        "s1_summary_sheet": {k: float(v) for k, v in s.items() if isinstance(v, (int, float))},
        "conflicts_between_sheets": [
            {"pair": f"{p[0]}->{p[1]}", "kept": f"{a} {pa}", "other": f"{b} {pb}"} for p, a, pa, b, pb in conflicts
        ],
    }


def coverage(model: list[str]) -> dict:
    n302 = list(names.neurons_302())
    idx = [n302.index(x) for x in model]
    anat = creamer.anatomy(model)
    chem = anat["chem_conn"] > 0
    gap = anat["gap_conn"] > 0
    off = ~np.eye(len(model), dtype=bool)
    P, R = ripoll.peptide_expression()
    genes, E = ripoll.cengen_threshold4()
    gi = {g: i for i, g in enumerate(genes)}
    g2w = cengen.gene_to_wormbase()
    rec = np.stack([E[gi[g2w[c.receptor]]] for c in ripoll.monoamine_couples()])
    rel_p = tr.pereira_monoamine_release()
    rel_w = tr.wang_monoamine_release()
    pred, _, _ = elegansign.sign_predictions()
    pre_post = {a for a, _ in pred} | {b for _, b in pred}
    chem_pairs = [(model[j], model[i]) for i, j in zip(*np.where(chem & off))]
    signed = collections.Counter(pred.get(p, "missing") for p in chem_pairs)
    rows = [
        ("Creamer connectome: any chemical or gap edge (within the model set)",
         int((((chem | gap) & off).any(axis=0) | ((chem | gap) & off).any(axis=1)).sum())),
        ("EleganSign: appears as pre or post in a prediction", sum(x in pre_post for x in model)),
        ("Peptide (92 couples): expresses >= 1 peptide gene", int(P[:, idx].any(axis=0).sum())),
        ("Peptide (92 couples): expresses >= 1 receptor gene", int(R[:, idx].any(axis=0).sum())),
        ("Monoamine (Pereira, as Ripoll): releases >= 1 monoamine", int(rel_p[idx].any(axis=1).sum())),
        ("Monoamine (Wang 2024, synthesis or uptake): uses >= 1 monoamine", int(rel_w[idx].any(axis=1).sum())),
        ("Monoamine: expresses >= 1 of the 14 receptors", int(rec[:, idx].any(axis=0).sum())),
        ("Ripoll anatomy table (range masks)", sum(x in n302 for x in model)),
        ("CeNGEN threshold-4 table (Ripoll, per neuron)", sum(x in n302 for x in model)),
    ]
    return {
        "model_neurons": len(model),
        "table": [{"source": a, "neurons_covered": b, "of": len(model)} for a, b in rows],
        "chemical_edges_offdiag": int((chem & off).sum()),
        "gap_pairs_offdiag_directed": int((gap & off).sum()),
        "chemical_edges_by_elegansign_prediction": _sorted_counter(signed),
        "monoamine_senders_in_model": {m: [model[k] for k, i in enumerate(idx) if rel_p[i, j]]
                                       for j, m in enumerate(tr.MONOAMINES)},
        "model_neurons_without_peptide_or_receptor": [model[k] for k, i in enumerate(idx)
                                                      if not P[:, i].any() and not R[:, i].any()],
    }


def write_md(res: dict, path: Path) -> None:
    L = ["# Phase 2 data checks", ""]
    inv = res["inventory"]
    L += ["## Recordings", "",
          f"- Randi WT export: {inv['randi_export_recordings']} recordings; Creamer's copy: {inv['creamer_recordings']}; "
          f"paper: {inv['paper_wt_animals']} WT animals.",
          f"- Only in the export: " + ", ".join(f"{d['name']} ({d['stim_events']} stim events)" for d in inv["only_in_export"]),
          f"- unc-31: {inv['unc31_paper_animals']} animals in the paper; archive {inv['unc31_archive']}.", ""]
    cov = res["coverage"]
    L += ["## Coverage of the model's neuron set", "", f"Model neurons: {cov['model_neurons']} (exact, from the 80 training animals).", "",
          "| Source | Neurons covered |", "|---|---|"]
    L += [f"| {r['source']} | {r['neurons_covered']} / {r['of']} |" for r in cov["table"]]
    L += ["", f"Chemical edges (off-diagonal): {cov['chemical_edges_offdiag']}; EleganSign prediction of these edges: "
          + ", ".join(f"{k}: {v}" for k, v in cov["chemical_edges_by_elegansign_prediction"].items()), ""]
    pep = res["peptide"]
    L += ["## Peptide layer (Ripoll-Sanchez 08062023)", "", "| Range | sum = aggregate | = long x mask | density file | density 01022024 | paper |",
          "|---|---|---|---|---|---|"]
    for rng in ripoll.RANGES:
        d = pep[rng]
        L.append(f"| {rng} | {d['sum_equals_aggregate']} | {d['equals_long_times_range_mask']} | {d['density_dir_08062023']} | "
                 f"{d['density_dir_01022024']} | {d.get('paper_density', '')} |")
    L += ["", f"Couple order vs CeNGEN gene ids: {pep['couple_order_check_via_cengen_ids']['counts']}", ""]
    mo = res["monoamine"]
    L += ["## Monoamine layer", "",
          f"- Rebuild with all Pereira 5-HT neurons: equal = {mo['rebuild_pereira_all_5HT']['equals_published']} "
          f"({mo['rebuild_pereira_all_5HT']['entries_differing']} entries differ).",
          f"- Rebuild without AIM, RIH, VC4, VC5 as 5-HT senders: equal = "
          f"{mo['rebuild_pereira_without_AIM_RIH_VC4_VC5']['equals_published']}.",
          f"- Published file: {mo['published_file']}", f"- Density by monoamine subset: {mo['density_by_monoamine_subset']}", ""]
    es = res["elegansign"]
    L += ["## EleganSign", "", f"- Pairs by source: {es['pairs_by_source']}", f"- Predictions: {es['predictions']}",
          f"- Conflicts between sheets (S1 kept): {es['conflicts_between_sheets']}", ""]
    nm = res["names"]
    L += ["## Names", "", f"- Creamer data labels not standard: {nm['creamer_data']['labels_not_standard']}",
          f"- Creamer anatomy cell_ids: {nm['creamer_anatomy_cell_ids']}",
          f"- Randi export raw labels (not used; Creamer's copy is cleaned): "
          f"{len(nm['randi_export']['labels_not_standard'])} distinct non-standard labels "
          f"(e.g. class-level or uncertain: {list(nm['randi_export']['labels_not_standard'])[:12]}); full list in JSON.", ""]
    path.write_text("\n".join(L) + "\n")


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--seed", type=int, default=0, help="unused (deterministic); recorded for the run")
    args = ap.parse_args()
    set_seed(args.seed)
    model = creamer.training_neurons()
    res = {
        "inventory": inventory(),
        "names": name_checks(model),
        "peptide": peptide_checks(),
        "monoamine": monoamine_checks(),
        "elegansign": elegansign_checks(),
        "coverage": coverage(model),
        "paper_numbers": PAPER,
    }
    out = run_dir()
    (out / "data_checks.json").write_text(json.dumps(res, indent=1, default=str) + "\n")
    write_md(res, out / "data_checks.md")
    print((out / "data_checks.md").read_text())


if __name__ == "__main__":
    main()
