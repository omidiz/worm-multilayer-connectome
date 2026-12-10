"""CeNGEN (Taylor et al. 2021) threshold-4 table from cengen.org (``021821_stringent_threshold4.csv``).

Used for gene-name <-> WormBase-id mapping and for checks. The expression that
enters the layers is the per-neuron threshold-4 table published by
Ripoll-Sanchez et al. (``ripoll.cengen_threshold4``), as preregistered.
CeNGEN columns are neuron classes (e.g. AVA, IL2_DV), not single neurons.
"""

from __future__ import annotations

from functools import lru_cache

import pandas as pd

from src.config import DATA_DIR

CSV = DATA_DIR / "celegans" / "cengen2021" / "021821_stringent_threshold4.csv"


@lru_cache(maxsize=1)
def table() -> pd.DataFrame:
    d = pd.read_csv(CSV)
    return d.drop(columns=[d.columns[0]])


def gene_to_wormbase() -> dict[str, str]:
    """Upper-case gene name (e.g. SER-1) -> WormBase id."""
    d = table()
    return dict(zip(d["gene_name"].str.upper(), d["Wormbase_ID"]))


def classes() -> list[str]:
    return [c for c in table().columns if c not in ("gene_name", "Wormbase_ID")]
