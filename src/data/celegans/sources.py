"""Registry of C. elegans raw data sources.

Each entry is filled in only after the source URL and its citation have been
opened and verified (see notes/lit_review.md). Entries with ``url=None`` are
not yet verified and are skipped by scripts/download_data.py with a warning.
No URL may be added here without having been checked.
"""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class Source:
    key: str  # short identifier, also the subfolder name under data/celegans/
    description: str
    citation: str  # short citation; full DOI goes in notes/lit_review.md
    url: str | None = None  # direct download URL, verified
    filename: str | None = None  # name to save under data/celegans/<key>/
    sha256: str | None = None  # filled in after the first verified download


SOURCES: list[Source] = [
    Source("cook2019", "Wired connectome, adult hermaphrodite + male", "Cook et al. 2019"),
    Source("witvliet2021", "Wired connectomes across development", "Witvliet et al. 2021"),
    Source("nt_atlas", "Neurotransmitter identity atlas", "Hobert lab"),
    Source("cengen", "Single-neuron gene expression", "Taylor et al. 2021 (CeNGEN)"),
    Source("beets2023", "Neuropeptide GPCR-ligand pairs", "Beets et al. 2023"),
    Source("ripoll2023", "Neuropeptide connectome", "Ripoll-Sanchez et al. 2023"),
    Source("bentley2016", "Multilayer connectome incl. monoamines", "Bentley et al. 2016"),
    Source("randi2023", "Signal propagation atlas incl. mutants", "Randi et al. 2023"),
    Source("atanas2023", "Whole-brain activity, freely moving", "Atanas et al. 2023 / WormWideWeb"),
]
