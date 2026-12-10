"""C. elegans layer inputs on a model's neuron set (species-specific assembly).

Collects, for a list of neurons (standard names), everything the generic code in
``src/network`` needs: chemical and gap-junction matrices (Creamer's
``load_anatomical_data``, comb_style 'or'), EleganSign predictions, and the
gene-level expression matrices and couple lists of the wireless layers.
"""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np

from src.data.celegans import cengen, creamer, elegansign, names, ripoll
from src.data.celegans import transmitters as tr


@dataclass
class CoupleInputs:
    """Gene-level expression and couple list of one wireless layer (rows = model neurons)."""

    sender_genes: list[str]
    receiver_genes: list[str]
    sender_expr: np.ndarray  # (n, len(sender_genes)) uint8
    receiver_expr: np.ndarray  # (n, len(receiver_genes)) uint8
    couples: list[tuple[int, int]]  # (sender gene index, receiver gene index)
    labels: list[str]  # "LIGAND:RECEPTOR" per couple, in the published order


@dataclass
class CelegansInputs:
    neurons: list[str]
    chem: np.ndarray  # receiver x sender, synapse counts summed over the four connectomes
    gap: np.ndarray  # symmetric
    predicted_sign: np.ndarray  # receiver x sender: +1, -1, 0
    sign_source: dict  # (pre, post) -> EleganSign sheet, for pairs with a chemical edge
    range_masks: dict[str, np.ndarray]  # short / mid / long (bool, n x n)
    peptide: CoupleInputs
    monoamine: CoupleInputs  # Pereira 2015 senders (as Ripoll-Sanchez), primary
    monoamine_wang: CoupleInputs  # Wang 2024 senders (synthesis or uptake), secondary M3w


def _unique_rows(vectors: np.ndarray, genes: list[str]) -> tuple[list[str], np.ndarray]:
    """Gene-level matrix from per-couple vectors; raises if one gene has two different vectors."""
    out: dict[str, np.ndarray] = {}
    for g, v in zip(genes, vectors):
        if g in out and not np.array_equal(out[g], v):
            raise ValueError(f"gene {g}: different expression vectors in different couples")
        out[g] = v
    keys = list(out)
    return keys, np.stack([out[k] for k in keys], axis=1)


def peptide_inputs(idx: list[int]) -> CoupleInputs:
    P, R = ripoll.peptide_expression()  # (92, 302)
    cps = ripoll.peptide_couples()
    lig, lig_mat = _unique_rows(P, [c.ligand for c in cps])
    rec, rec_mat = _unique_rows(R, [c.receptor for c in cps])
    couples = [(lig.index(c.ligand), rec.index(c.receptor)) for c in cps]
    return CoupleInputs(lig, rec, lig_mat[idx].astype(np.uint8), rec_mat[idx].astype(np.uint8), couples,
                        [f"{c.ligand}:{c.receptor}" for c in cps])


def monoamine_inputs(idx: list[int], release: np.ndarray) -> CoupleInputs:
    genes, E = ripoll.cengen_threshold4()
    gi = {g: i for i, g in enumerate(genes)}
    g2w = cengen.gene_to_wormbase()
    cps = ripoll.monoamine_couples()
    rec = [c.receptor for c in cps]
    rec_mat = np.stack([E[gi[g2w[g]]] for g in rec], axis=1)
    couples = [(tr.MONOAMINES.index(c.ligand), k) for k, c in enumerate(cps)]
    return CoupleInputs(list(tr.MONOAMINES), rec, release[idx].astype(np.uint8), rec_mat[idx].astype(np.uint8),
                        couples, [f"{c.ligand}:{c.receptor}" for c in cps])


def build_inputs(neurons: list[str] | None = None) -> CelegansInputs:
    """All layer inputs for ``neurons`` (default: the model's neuron set from the training animals)."""
    neurons = list(creamer.training_neurons() if neurons is None else neurons)
    n302 = list(names.neurons_302())
    idx = [n302.index(x) for x in neurons]
    anat = creamer.anatomy(neurons)
    chem, gap = np.asarray(anat["chem_conn"]), np.asarray(anat["gap_conn"])
    pred, src, _ = elegansign.sign_predictions()
    n = len(neurons)
    ps = np.zeros((n, n), np.int8)
    sign_source = {}
    for i in range(n):  # receiver
        for j in range(n):  # sender
            p = pred.get((neurons[j], neurons[i]))
            if p in ("+", "-"):
                ps[i, j] = 1 if p == "+" else -1
            if chem[i, j] > 0 and p is not None:
                sign_source[(neurons[j], neurons[i])] = src[(neurons[j], neurons[i])]
    masks = {k: v[np.ix_(idx, idx)] for k, v in ripoll.range_masks().items()}
    return CelegansInputs(
        neurons=neurons, chem=chem, gap=gap, predicted_sign=ps, sign_source=sign_source, range_masks=masks,
        peptide=peptide_inputs(idx),
        monoamine=monoamine_inputs(idx, tr.pereira_monoamine_release()),
        monoamine_wang=monoamine_inputs(idx, tr.wang_monoamine_release()),
    )
