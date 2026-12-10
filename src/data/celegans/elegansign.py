"""EleganSign synaptic sign predictions (Fenyves et al. 2020, NT+R method).

S1 Data: predictions for the WormWiring chemical connectome (primary). S5 Data:
the same method applied to the Cook et al. 2019 and Varshney et al. 2011
reconstructions; used only for (pre, post) pairs absent from S1 (preregistration
Section 4). Prediction per ordered pair: '+', '-', 'complex' or 'no pred'.
"""

from __future__ import annotations

from functools import lru_cache

import pandas as pd

from src.config import DATA_DIR
from src.data.celegans.names import standard_name

DIR = DATA_DIR / "celegans" / "fenyves2020"
SHEETS = (
    ("S1_Data.xlsx", "5. Sign prediction", "S1 (WormWiring)"),
    ("S5_Data.xlsx", "5. Sign prediction (Cook)", "S5 (Cook 2019)"),
    ("S5_Data.xlsx", "5. Sign prediction (Varshney)", "S5 (Varshney 2011)"),
)
COL_PRE, COL_POST, COL_POLARITY = 0, 3, 16
VALID = ("+", "-", "complex", "no pred")


def _read(file: str, sheet: str) -> dict[tuple[str, str], str]:
    d = pd.read_excel(DIR / file, sheet_name=sheet, header=None).iloc[2:]
    out = {}
    for pre, post, pol in zip(d[COL_PRE], d[COL_POST], d[COL_POLARITY]):
        if pd.isna(pre) and pd.isna(post):
            continue  # blank rows at the end of a sheet
        a, b = standard_name(pre), standard_name(post)
        pol = str(pol).strip()
        if a is None or b is None:
            raise ValueError(f"{file}/{sheet}: unknown neuron name {pre!r} or {post!r}")
        if pol not in VALID:
            raise ValueError(f"{file}/{sheet}: unexpected polarity {pol!r}")
        if (a, b) in out and out[(a, b)] != pol:
            raise ValueError(f"{file}/{sheet}: conflicting predictions for {a}->{b}")
        out[(a, b)] = pol
    return out


@lru_cache(maxsize=1)
def sheets() -> dict[str, dict[tuple[str, str], str]]:
    return {label: _read(f, s) for f, s, label in SHEETS}


def sign_predictions() -> tuple[dict[tuple[str, str], str], dict[tuple[str, str], str], list[tuple]]:
    """(prediction, source label, conflicts) per (pre, post) pair.

    S1 first; pairs absent from S1 take S5 Cook, then S5 Varshney. ``conflicts``
    lists pairs whose S5 predictions disagree with each other or with S1
    (reported; S1 wins, then Cook).
    """
    pred, src, conflicts = {}, {}, []
    for label, table in sheets().items():
        for pair, pol in table.items():
            if pair not in pred:
                pred[pair], src[pair] = pol, label
            elif pred[pair] != pol:
                conflicts.append((pair, src[pair], pred[pair], label, pol))
    return pred, src, conflicts
