"""Standard C. elegans neuron names.

The standard is the naming of Creamer et al.'s code and data (the model's neuron
set comes from there): upper case, bilateral and dorsoventral suffixes as usual
(AVAL, IL2DR), motor-neuron numbers **without** zero padding (AS1, DA9, VC4).
Sources that pad numbers (Ripoll-Sanchez, CeNGEN per-neuron tables: AS01) or
use other spellings are converted with ``standard_name``.

The reference list of the 302 hermaphrodite neurons is Ripoll-Sanchez et al.'s
``26012022_num_neuronID.txt`` (also the row order of their networks).
"""

from __future__ import annotations

import re
from functools import lru_cache

from src.config import DATA_DIR

RIPOLL_DIR = DATA_DIR / "celegans" / "ripoll2023_repo"

_PADDED = re.compile(r"^(AS|DA|DB|DD|VA|VB|VC|VD)0*(\d+)$")
# spellings seen in the sources that denote one of the 302 neurons
_ALIASES = {
    "DB1/3": "DB1",  # Pereira et al. 2015 Table 2 (DB1 and DB3 identities swapped in the literature)
    "DB3/1": "DB3",
}


def standard_name(raw: str | None) -> str | None:
    """Standard name of one neuron label, or None if it is not a neuron name.

    Strips quotes and white space, upper-cases, removes zero padding of
    motor-neuron numbers and resolves known aliases. Labels with '?' or other
    uncertainty markers, empty labels and anything that is not one of the 302
    neurons return None (unidentified).
    """
    if raw is None:
        return None
    s = str(raw).strip().strip("'\"").strip()
    if not s or "?" in s:
        return None
    s = _ALIASES.get(s, s)
    s = s.upper()
    m = _PADDED.match(s)
    if m:
        s = f"{m.group(1)}{int(m.group(2))}"
    return s if s in set(neurons_302()) else None


@lru_cache(maxsize=1)
def neurons_302() -> tuple[str, ...]:
    """The 302 hermaphrodite neurons in Ripoll-Sanchez et al.'s order, standard names."""
    path = RIPOLL_DIR / "Scripts & data" / "26012022_num_neuronID.txt"
    out = []
    for line in path.read_text(encoding="utf-8-sig").splitlines()[1:]:
        parts = line.split("\t")
        if len(parts) >= 2 and parts[1].strip():
            s = parts[1].strip().upper()
            m = _PADDED.match(s)
            out.append(f"{m.group(1)}{int(m.group(2))}" if m else s)
    if len(out) != 302 or len(set(out)) != 302:
        raise ValueError(f"expected 302 unique neurons in {path}, found {len(out)} ({len(set(out))} unique)")
    return tuple(out)


def standardize_all(raw: list[str]) -> tuple[list[str | None], list[str]]:
    """Standard names for a list of labels and the labels that could not be mapped."""
    std = [standard_name(r) for r in raw]
    bad = sorted({str(r) for r, s in zip(raw, std) if s is None and str(r).strip() not in ("", "nan")})
    return std, bad
