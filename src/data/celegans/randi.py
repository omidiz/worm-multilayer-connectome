"""Randi et al. 2023 wild-type export (OSF e2syt ``exported_data.tar.gz``): inventory only.

The models use Creamer et al.'s preprocessed copy of these recordings (OSF
qxhjd). This module reads only file names, dataset names, neuron labels and
stimulation metadata of the export (no ``gcamp`` traces), to compare the two
copies. The *unc-31* archive is never read here (it stays locked).
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

from src.config import DATA_DIR

EXPORT = DATA_DIR / "celegans" / "randi2023_wt" / "extracted" / "exported_data"


@dataclass
class ExportRecording:
    index: int
    ds_name: str  # e.g. pumpprobe_20210824_104000
    labels: list[str]  # raw labels, one per recorded column ('' = unlabelled)
    n_stim: int


def inventory() -> list[ExportRecording]:
    if not EXPORT.exists():
        raise FileNotFoundError(f"{EXPORT} missing: run scripts/download_data.py --only randi2023_wt")
    idx = sorted(int(p.name.split("_")[0]) for p in EXPORT.glob("*_ds_name.txt"))
    out = []
    for i in idx:
        ds = Path((EXPORT / f"{i}_ds_name.txt").read_text().strip().rstrip("/")).name
        labels = [s.strip() for s in (EXPORT / f"{i}_labels.txt").read_text().split("\n")]
        if labels and labels[-1] == "":
            labels = labels[:-1]
        stim = [s for s in (EXPORT / f"{i}_stim_neurons.txt").read_text().split() if s.strip()]
        out.append(ExportRecording(i, ds, labels, len(stim)))
    return out
