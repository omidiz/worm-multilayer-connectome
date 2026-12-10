"""Ripoll-Sanchez et al. 2023 neuropeptide and monoamine networks and their inputs.

Orientation. The published CSVs have rows = sending neuron, columns = receiving
neuron. **All functions here return the model orientation: rows = receiving
(postsynaptic) neuron, columns = sending neuron**, like Creamer's dynamics
matrix (``x_t[i] = sum_j W[i, j] x_{t-1}[j]``). Neuron order = ``names.neurons_302()``.

Sources (verified checksums in ``sources.py``):
- figshare 24187119 v3: individual NPP-GPCR networks, version 08062023, 92
  couples x short (SR) / mid (MR) / long (LR) range;
- figshare 24187113 v2: aggregate networks (same version);
- GitHub repository @ 6689619: couple lists (peptide, monoamine), CeNGEN
  threshold-4 expression used by the authors, anatomical table (range masks),
  aggregate monoamine network (08062023).
"""

from __future__ import annotations

import csv
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path

import numpy as np

from src.config import DATA_DIR
from src.data.celegans.names import neurons_302, standard_name

ROOT = DATA_DIR / "celegans"
REPO = ROOT / "ripoll2023_repo"
SCRIPTS = REPO / "Scripts & data"
COUPLES_DIR = ROOT / "ripoll2023_figshare_couples"
AGG_DIR = ROOT / "ripoll2023_figshare_aggregate"
VERSION = "08062023"
RANGES = ("short", "mid", "long")
_RANGE_TAG = {"short": "SR", "mid": "MR", "long": "LR"}
MONOAMINE_CSV = REPO / "Adjacency matrices for networks" / "08062023_monoamine_connectome.csv"
MONOAMINE_COUPLES_CSV = SCRIPTS / "05062023_Ligand-receptor-interactions_Mon_from_Barry_Bentley.csv"
PEPTIDE_COUPLES_CSV = SCRIPTS / "20230602_Ligand_receptors_interactions_all_EC50_explicit_500nM.csv"
CENGEN_CSV = SCRIPTS / "30072020_CENGEN_threshold4_expression_NPP_NPR_MR_LGC_allneurons.csv"
ANATOMY_CSV = SCRIPTS / "072022_anatomical_class.csv"


# --------------------------------------------------------------------------- generic readers
def read_square_csv(path: Path) -> tuple[list[str], np.ndarray]:
    """Square matrix CSV with names in the first row and column (sender rows as published)."""
    rows = list(csv.reader(path.open(encoding="utf-8-sig")))
    cols = [standard_name(c) for c in rows[0][1:]]
    names = [standard_name(r[0]) for r in rows[1:]]
    if names != cols or None in names:
        raise ValueError(f"{path.name}: row/column names differ or are not standard neuron names")
    return names, np.array([[float(x) for x in r[1:]] for r in rows[1:]])


def _to_model(names: list[str], sender_rows: np.ndarray) -> np.ndarray:
    """Reorder to neurons_302() and transpose to rows = receiver."""
    order = [names.index(n) for n in neurons_302()]
    return sender_rows[np.ix_(order, order)].T


# --------------------------------------------------------------------------- couples
@dataclass(frozen=True)
class Couple:
    index: int  # 1-based number in the published file names (row order of the couple list)
    ligand: str  # gene, upper case (e.g. NLP-40) or monoamine code (Ser, DA, Oct, Tyr)
    receptor: str  # gene, upper case


@lru_cache(maxsize=1)
def peptide_couples() -> tuple[Couple, ...]:
    """The 92 NPP-GPCR couples (EC50 <= 500 nM), in the authors' order (network001...)."""
    rows = list(csv.DictReader(PEPTIDE_COUPLES_CSV.open(encoding="utf-8-sig")))
    return tuple(Couple(i + 1, r["GeneLigand"].strip().upper(), r["GeneGPCR"].strip().upper())
                 for i, r in enumerate(rows) if r["GeneLigand"].strip())


@lru_cache(maxsize=1)
def monoamine_couples() -> tuple[Couple, ...]:
    """The 14 monoamine-receptor couples (Bentley et al. 2016 via Ripoll-Sanchez)."""
    rows = list(csv.reader(MONOAMINE_COUPLES_CSV.open(encoding="utf-8-sig")))
    out = [Couple(i + 1, r[1].strip(), r[0].strip().upper()) for i, r in enumerate(rows[1:]) if r and r[0].strip()]
    return tuple(out)


# --------------------------------------------------------------------------- peptide networks
def _couple_file(index: int, rng: str) -> Path:
    tag = _RANGE_TAG[rng]
    return COUPLES_DIR / f"Individual_{tag}{VERSION}_neuropeptide_network{index:03d}_{rng}_range_model.csv"


@lru_cache(maxsize=4)
def peptide_couple_matrices(rng: str) -> np.ndarray:
    """Published per-couple matrices, shape (92, 302, 302), model orientation (receiver, sender)."""
    out = []
    for c in peptide_couples():
        names, m = read_square_csv(_couple_file(c.index, rng))
        out.append(_to_model(names, m))
    return np.stack(out)


@lru_cache(maxsize=4)
def peptide_aggregate(rng: str) -> np.ndarray:
    names, m = read_square_csv(AGG_DIR / f"{VERSION}_neuropeptide_connectome_{rng}_range_model.csv")
    return _to_model(names, m)


def peptide_expression() -> tuple[np.ndarray, np.ndarray]:
    """Binary sender (peptide) and receiver (receptor) vectors per couple, from the long-range files.

    Returns P, R of shape (92, 302) with LR_c[receiver, sender] = R[c, receiver] * P[c, sender];
    raises if a long-range matrix is not such an outer product.
    """
    lr = peptide_couple_matrices("long")
    P = lr.any(axis=1).astype(np.int8)  # sender columns with any receiver
    R = lr.any(axis=2).astype(np.int8)
    for c in range(lr.shape[0]):
        if not np.array_equal(lr[c], np.outer(R[c], P[c])):
            raise ValueError(f"couple {c + 1}: long-range matrix is not a binary outer product")
    return P, R


# --------------------------------------------------------------------------- range masks
def range_masks() -> dict[str, np.ndarray]:
    """Anatomical range masks (302 x 302, symmetric) rebuilt as in the authors' MATLAB code.

    Short range: shared local networks 2:17, 27:35, 39:41; mid range: shared head
    region, local network 17, shared midbody region or shared tail region (functions
    Obtain_local_networks / Group_local_networks of Run_all_analysis_from_paper.m).
    Long range: all pairs.
    """
    rows = list(csv.reader(ANATOMY_CSV.open(encoding="utf-8-sig")))
    neurons = [standard_name(r[0]) for r in rows[1:]]
    if neurons != list(neurons_302()):
        raise ValueError("anatomy table neuron order differs from neurons_302()")
    vals = np.array([[float(x) for x in r[5:]] for r in rows[1:]]) > 0  # MATLAB table columns 6..46
    n = len(neurons)

    def col(c):
        return vals[:, c - 6]

    def block(cols):
        m = np.zeros((n, n), bool)
        for c in cols:
            v = col(c)
            m |= np.outer(v, v)
        return m

    def region(cols):
        v = np.zeros(n, bool)
        for c in cols:
            v |= col(c)
        return np.outer(v, v)

    short = block([i + 5 for i in [*range(2, 18), *range(27, 36), *range(39, 42)]])
    mid = region([*range(6, 23), 34]) | block([22]) | region([32, 33, *range(35, 41)]) | region([44, 45, 46])
    return {"short": short, "mid": mid, "long": np.ones((n, n), bool)}


# --------------------------------------------------------------------------- expression (authors' CeNGEN file)
@lru_cache(maxsize=1)
def cengen_threshold4() -> tuple[list[str], np.ndarray]:
    """Authors' CeNGEN threshold-4 table: (WormBase gene ids, binary array genes x 302 neurons)."""
    rows = list(csv.reader(CENGEN_CSV.open(encoding="utf-8-sig"), delimiter=";"))
    cols = [standard_name(c) for c in rows[0][1:]]
    if None in cols or sorted(cols) != sorted(neurons_302()):
        raise ValueError("CeNGEN file columns are not the 302 neurons")
    order = [cols.index(n) for n in neurons_302()]
    genes = [r[0].strip() for r in rows[1:]]
    vals = np.array([[float(x.replace(",", ".")) for x in r[1:]] for r in rows[1:]])[:, order]
    return genes, (vals > 0).astype(np.int8)


# --------------------------------------------------------------------------- monoamines
@lru_cache(maxsize=1)
def monoamine_aggregate() -> np.ndarray:
    """Published aggregate monoamine network (counts of couples per pair), model orientation."""
    names, m = read_square_csv(MONOAMINE_CSV)
    return _to_model(names, m)


def density_dir(adj: np.ndarray) -> float:
    """Brain Connectivity Toolbox density_dir: non-zero off-diagonal entries / (N^2 - N)."""
    n = adj.shape[0]
    off = ~np.eye(n, dtype=bool)
    return float(((adj != 0) & off).sum() / (n * n - n))

