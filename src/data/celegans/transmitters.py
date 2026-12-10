"""Neurotransmitter identity: Pereira et al. 2015 (Table 2) and Wang et al. 2024 (Supp. File 2).

Monoamine codes follow Ripoll-Sanchez et al.'s couple list: ``Ser`` (serotonin,
5-HT), ``DA`` (dopamine), ``Oct`` (octopamine), ``Tyr`` (tyramine).
"""

from __future__ import annotations

import xml.etree.ElementTree as ET
from functools import lru_cache

import numpy as np
import pandas as pd

from src.config import DATA_DIR
from src.data.celegans.names import neurons_302, standard_name

PEREIRA_XML = DATA_DIR / "celegans" / "pereira2015" / "elife-12432-v2.xml"
WANG_SUPP2 = DATA_DIR / "celegans" / "wang2024" / "elife-95402-supp2-v1.xlsx"
MONOAMINES = ("Ser", "DA", "Oct", "Tyr")

# Ripoll-Sanchez et al.'s monoamine network (08062023) is reproduced exactly from
# Pereira 2015 Table 2 only if these neurons are NOT counted as serotonin senders
# (scripts/phase2/data_checks.py). AIM and RIH take up 5-HT without synthesizing it
# (Wang et al. 2024 Supp. File 2: "5-HT (uptake)"); for VC4 and VC5 Wang et al.
# report tph-1 but no bas-1 ("5-HT (alternative synthesis/uptake mechanism)").
RIPOLL_EXCLUDED_SEROTONIN = ("AIML", "AIMR", "RIH", "VC4", "VC5")


def _pereira_rule(code: str, text: str) -> bool:
    return {
        "Ser": "5HT" in text,
        "DA": text.strip() == "DA",
        "Oct": "Octopamine" in text,
        "Tyr": "Tyramine" in text,
    }[code]


@lru_cache(maxsize=1)
def pereira_table2() -> dict[str, str]:
    """Neuron (standard name) -> transmitter text of Pereira et al. 2015 Table 2."""
    root = ET.parse(PEREIRA_XML).getroot()
    tw = [t for t in root.iter("table-wrap") if t.get("id") == "tbl2"][0]
    out = {}
    for tr in tw.iter("tr"):
        cells = [" ".join("".join(c.itertext()).split()) for c in tr if c.tag in ("td", "th")]
        if len(cells) >= 3 and cells[1] != "Neuron":
            name = standard_name(cells[1])
            if name is not None:
                out[name] = cells[2]
    return out


def pereira_monoamine_release(exclude=RIPOLL_EXCLUDED_SEROTONIN) -> np.ndarray:
    """Binary (302, 4) matrix: neuron releases monoamine (columns MONOAMINES), Pereira 2015.

    ``exclude`` lists neurons not counted as serotonin senders (default: as in
    Ripoll-Sanchez et al.'s published network).
    """
    t = pereira_table2()
    out = np.zeros((302, len(MONOAMINES)), np.int8)
    for i, n in enumerate(neurons_302()):
        for k, code in enumerate(MONOAMINES):
            if _pereira_rule(code, t.get(n, "")) and not (code == "Ser" and n in exclude):
                out[i, k] = 1
    return out


@lru_cache(maxsize=1)
def wang2024_table() -> pd.DataFrame:
    """Wang et al. 2024 Supp. File 2 (hermaphrodite): one row per neuron, standard names."""
    d = pd.read_excel(WANG_SUPP2, header=None)
    header_row = next(i for i in range(10) if str(d.iloc[i, 2]).strip() == "Neuron")
    cols = [str(c).strip() for c in d.iloc[header_row]]
    body = d.iloc[header_row + 1:].copy()
    body.columns = [f"c{i}" for i in range(len(cols))]
    body["neuron"] = [standard_name(x) for x in body["c2"]]
    body = body[body["neuron"].notna()].copy()
    for k, c in (("nt1", "c20"), ("nt2", "c21"), ("nt3", "c22")):
        body[k] = [("" if pd.isna(x) else str(x).strip()) for x in body[c]]
    body.attrs["columns"] = cols
    return body.set_index("neuron")


def wang_monoamine_release() -> np.ndarray:
    """Binary (302, 4): neuron uses the monoamine by synthesis **or** uptake (Wang et al. 2024).

    Preregistered secondary layer M3w. A monoamine counts if it is named in any of
    the three neurotransmitter columns (synthesis, uptake or "alternative
    synthesis/uptake"); male-only entries ("male - ...") do not count.
    """
    t = wang2024_table()
    keys = {"Ser": ("5-HT",), "DA": ("DA", "dopamine"), "Oct": ("octopamine",), "Tyr": ("tyramine",)}
    out = np.zeros((302, len(MONOAMINES)), np.int8)
    for i, n in enumerate(neurons_302()):
        if n not in t.index:
            continue
        texts = [s for s in (t.at[n, "nt1"], t.at[n, "nt2"], t.at[n, "nt3"]) if s]
        texts = [s for s in texts if not s.strip().lower().startswith("male")]
        for k, code in enumerate(MONOAMINES):
            if any(any(_has_token(s, key) for key in keys[code]) for s in texts):
                out[i, k] = 1
    return out


def _has_token(text: str, key: str) -> bool:
    """Whole-token match ('DA' must not match inside another word)."""
    import re

    return re.search(rf"(?<![A-Za-z]){re.escape(key)}(?![A-Za-z])", text, flags=re.IGNORECASE if len(key) > 3 else 0) is not None
