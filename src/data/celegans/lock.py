"""Test-set lock (preregistration Section 1).

Until ``results/prereg/unlock.json`` exists, loaders return no response traces
of held-out wild-type test animals and nothing at all from the unc-31 data.
Test-animal *metadata* (stimulation events, which neurons were recorded) may be
read; it never contains response values.
"""

from __future__ import annotations

from pathlib import Path

from src.config import RESULTS_DIR


class TestDataLocked(PermissionError):
    """Raised when locked test data are requested before unlock."""


def unlock_file() -> Path:
    return RESULTS_DIR / "prereg" / "unlock.json"


def is_unlocked() -> bool:
    return unlock_file().exists()


def require_unlocked(what: str) -> None:
    if not is_unlocked():
        raise TestDataLocked(
            f"{what} is locked test data: it may be read only after all preregistered fits are "
            f"finished and {unlock_file()} has been written (preregistration Section 1)."
        )
