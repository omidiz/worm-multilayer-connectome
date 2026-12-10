"""Creamer et al. data and code: recordings, train/test split, preprocessing, connectome.

The preprocessed recordings on OSF (qxhjd, ``2025_creamer_lds.zip``) hold, per
recording folder ``pumpprobe_<date>_<time>/``: ``neural_data.txt`` (time x
neurons, raw traces with NaNs), ``nan_mask.txt``, ``cell_ids.txt``,
``stim_frame_indicies.txt`` and ``stim_cell_indicies.txt``. Creamer's
``load_data`` expects ``funcon_preprocessed_data.pkl`` per folder; the step that
creates it is commented out in ``create_data_set.py`` (commit bba43302d50a). We
apply exactly that commented-out step with Creamer's own
``loading_utilities.preprocess_data`` (decision recorded in notes/decisions.md).

Creamer's code is imported from the pinned checkout (``data/celegans/creamer2025_code``),
never modified. Where ``mpi4py`` is not installed, a single-process stand-in is
registered so that the modules import; it is used only for single-process work.
"""

from __future__ import annotations

import contextlib
import os
import sys
import types
from dataclasses import dataclass
from pathlib import Path

import numpy as np

from src.config import DATA_DIR
from src.data.celegans.lock import require_unlocked

CODE_DIR = DATA_DIR / "celegans" / "creamer2025_code"
DATA_ROOT = DATA_DIR / "celegans" / "creamer2025_data" / "extracted" / "2025_creamer_lds"
CREAMER_COMMIT = "bba43302d50a4947804d98b01779856e648237cc"

# Paper configuration (submission_params/slurm_example.yml + create_data_set.yml)
START_INDEX = 120
FILTER_SIZE = 2
CORRECT_PHOTOBLEACH = True
NUM_TRAIN = 80
NEURON_FREQ = 0.1
BLACK_LIST = ("AWCL", "AWCR")
SAMPLE_RATE = 2.0  # Hz


# --------------------------------------------------------------------------- code import
def _install_mpi_stub() -> None:
    """Single-rank stand-in for mpi4py (only if the real package is absent)."""
    try:
        import mpi4py  # noqa: F401
        return
    except ImportError:
        pass

    class _Comm:
        def Get_rank(self):
            return 0

        def Get_size(self):
            return 1

        def bcast(self, obj, root=0):
            return obj

        def send(self, *a, **k):
            raise RuntimeError("mpi stub: send needs real MPI")

        def recv(self, *a, **k):
            raise RuntimeError("mpi stub: recv needs real MPI")

    mpi = types.ModuleType("mpi4py")
    mpi.MPI = types.SimpleNamespace(COMM_WORLD=_Comm())
    util = types.ModuleType("mpi4py.util")
    pkl5 = types.ModuleType("mpi4py.util.pkl5")
    pkl5.Intracomm = lambda comm: comm
    util.pkl5 = pkl5
    mpi.util = util
    mpi.__worm_stub__ = True
    sys.modules.update({"mpi4py": mpi, "mpi4py.MPI": mpi.MPI, "mpi4py.util": util, "mpi4py.util.pkl5": pkl5})


def creamer_modules():
    """Import Creamer's modules from the pinned checkout (unmodified)."""
    if not (CODE_DIR / "ssm_classes.py").exists():
        raise FileNotFoundError(f"{CODE_DIR} missing: run scripts/download_data.py --only creamer2025_code")
    _install_mpi_stub()
    if str(CODE_DIR) not in sys.path:
        sys.path.insert(0, str(CODE_DIR))
    import analysis_utilities as au  # noqa: E402
    import lgssm_utilities as lgu  # noqa: E402
    import loading_utilities as lu  # noqa: E402
    import ssm_classes as ssm  # noqa: E402

    return types.SimpleNamespace(au=au, lu=lu, lgu=lgu, ssm=ssm)


@contextlib.contextmanager
def in_code_dir():
    """Creamer's anatomy loader uses paths relative to its repository root."""
    old = os.getcwd()
    os.chdir(CODE_DIR)
    try:
        yield
    finally:
        os.chdir(old)


# --------------------------------------------------------------------------- recordings and split
def recordings() -> list[str]:
    """All recording folder names, sorted as Creamer's loader sorts them."""
    if not DATA_ROOT.exists():
        raise FileNotFoundError(f"{DATA_ROOT} missing: run scripts/download_data.py --only creamer2025_data")
    # Creamer sorts the paths found by rglob; folder names are unique and flat
    return sorted(p.name for p in DATA_ROOT.iterdir() if (p / "neural_data.txt").exists())


def split(hold_out_start: float, num_data_sets: int = NUM_TRAIN, names: list[str] | None = None):
    """Train/test recording names exactly as Creamer's ``load_data(hold_out='worm')``.

    Returns (train, test) in Creamer's order (train: sorted order with test
    removed; test: popped in reverse index order, as his code appends them).
    """
    names = list(recordings() if names is None else names)
    train = list(names)
    num_test = min(len(train) - num_data_sets, num_data_sets)
    start_ind = int(hold_out_start * len(train))
    test_inds = np.mod(np.arange(start_ind, start_ind + num_test), len(train))
    test = []
    for ti in reversed(sorted(test_inds)):
        test.append(train.pop(int(ti)))
    return train, test


# The split used by the preregistration (Section 1: hold_out_start = 0.9). The
# split that Creamer's released models were trained on is checked separately
# (scripts/phase2/check_released_models.py).
PREREG_HOLD_OUT_START = 0.9


def train_test_names() -> tuple[list[str], list[str]]:
    return split(PREREG_HOLD_OUT_START)


def is_test(name: str) -> bool:
    return name in set(train_test_names()[1])


# --------------------------------------------------------------------------- raw files
def _read_cell_ids(folder: Path) -> list[str]:
    out = []
    for line in (folder / "cell_ids.txt").read_text().splitlines():
        s = line.strip().strip('"')
        out.append(s)
    return out


def _read_ints(path: Path) -> np.ndarray:
    txt = path.read_text().strip()
    if not txt:
        return np.zeros(0, dtype=int)
    return np.atleast_1d(np.loadtxt(path, dtype=int, delimiter=","))


@dataclass
class RecordingMeta:
    """Response-free description of one recording (allowed for test animals)."""

    name: str
    cell_ids: list[str]  # per column; '' = unidentified
    num_frames: int
    stim_frames: np.ndarray  # frame index of each stimulation event (raw, before start_index cut)
    stim_cells: np.ndarray  # column index of the stimulated neuron (negative codes = invalid)
    missing_frac: np.ndarray  # per column: fraction of frames marked missing in nan_mask.txt


def metadata(name: str) -> RecordingMeta:
    """Metadata only: never reads neural_data.txt (so it is allowed for test animals)."""
    folder = DATA_ROOT / name
    nan_mask = np.loadtxt(folder / "nan_mask.txt", delimiter=",", dtype=int).astype(bool)
    return RecordingMeta(
        name=name,
        cell_ids=_read_cell_ids(folder),
        num_frames=nan_mask.shape[0],
        stim_frames=_read_ints(folder / "stim_frame_indicies.txt"),
        stim_cells=_read_ints(folder / "stim_cell_indicies.txt"),
        missing_frac=nan_mask.mean(axis=0),
    )


def raw_traces(name: str) -> np.ndarray:
    """Raw traces (time x columns, NaN where missing). Test animals need the unlock file."""
    if is_test(name):
        require_unlocked(f"recording {name} (held-out wild-type test animal)")
    return np.loadtxt(DATA_ROOT / name / "neural_data.txt", delimiter=",")


def preprocessed(name: str) -> dict:
    """The commented-out preprocessing of create_data_set.py, applied with Creamer's code.

    Returns {'emissions', 'inputs', 'cell_ids', 'sample_rate'} as in his pickles.
    """
    cm = creamer_modules()
    meta = metadata(name)
    emissions = raw_traces(name)
    inputs = np.zeros_like(emissions)
    ok = (meta.stim_cells != -1) & (meta.stim_cells != -2) & (meta.stim_cells != -3)
    inputs[meta.stim_frames[ok], meta.stim_cells[ok]] = 1
    emissions, inputs = cm.lu.preprocess_data(emissions, inputs, start_index=START_INDEX,
                                             correct_photobleach=CORRECT_PHOTOBLEACH,
                                             filter_size=FILTER_SIZE, upsample_factor=1)
    return {"emissions": emissions, "inputs": inputs, "cell_ids": list(meta.cell_ids), "sample_rate": SAMPLE_RATE}


def remove_black_list(d: dict) -> dict:
    """As Creamer's load_data: drop AWCL/AWCR columns (first occurrence each)."""
    em, inp, ids = d["emissions"], d["inputs"], list(d["cell_ids"])
    for bl in BLACK_LIST:
        if bl in ids:
            idx = ids.index(bl)
            ids.pop(idx)
            em = np.delete(em, idx, axis=1)
            inp = np.delete(inp, idx, axis=1)
    return {**d, "emissions": em, "inputs": inp, "cell_ids": ids}


def neuron_set_from_masks(names: list[str], freq: float = NEURON_FREQ) -> list[str]:
    """Creamer's neuron set computed from the *raw* missing-data masks only.

    Creamer keeps neurons measured (<= 50% NaN after preprocessing) in >= 10% of
    the training recordings. Here "measured" uses nan_mask.txt (no response
    values), which may differ from the post-preprocessing NaNs for a few neurons;
    the exact set is computed from training animals by ``training_data``.
    """
    per_rec = []
    for n in names:
        m = metadata(n)
        ids = list(m.cell_ids)
        frac = list(m.missing_frac)
        for bl in BLACK_LIST:
            if bl in ids:
                i = ids.index(bl)
                ids.pop(i)
                frac.pop(i)
        per_rec.append({c: f <= 0.5 for c, f in zip(ids, frac) if c != ""})
    universe = sorted(set().union(*[set(d) for d in per_rec]))
    keep = [c for c in universe if np.mean([d.get(c, False) for d in per_rec]) >= freq]
    return keep


def training_data(names: list[str] | None = None) -> dict:
    """Aligned training data exactly as Creamer's load_data (training part only)."""
    cm = creamer_modules()
    train = train_test_names()[0] if names is None else names
    for n in train:
        if is_test(n):
            require_unlocked(f"recording {n} (held-out wild-type test animal)")
    recs = [remove_black_list(preprocessed(n)) for n in train]
    em, inp, ids = cm.lu.align_data_cell_ids([r["emissions"] for r in recs], [r["inputs"] for r in recs],
                                             [r["cell_ids"] for r in recs])
    measured = np.stack([np.mean(np.isnan(e), axis=0) <= 0.5 for e in em])
    keep = np.mean(measured, axis=0) >= NEURON_FREQ
    return {
        "names": list(train),
        "emissions": [e[:, keep] for e in em],
        "inputs": [i[:, keep] for i in inp],
        "cell_ids": [c for c, k in zip(ids, keep) if k],
        "sample_rate": SAMPLE_RATE,
    }


def anatomy(cell_ids: list[str], comb_style: str = "or") -> dict[str, np.ndarray]:
    """Creamer's load_anatomical_data for the given neurons (rows = post, columns = pre)."""
    cm = creamer_modules()
    with in_code_dir():
        return cm.au.load_anatomical_data(list(cell_ids), comb_style)


# --------------------------------------------------------------------------- cache
DERIVED_DIR = DATA_DIR / "celegans" / "derived"


def training_data_cached() -> dict:
    """``training_data()`` for the preregistered training split, cached under data/celegans/derived/.

    The cache key covers the Creamer commit, the preprocessing constants and the
    training recording names; the cache is a local convenience (gitignored,
    re-created on demand), never a source of data.
    """
    import hashlib
    import pickle

    train = train_test_names()[0]
    key = hashlib.sha256(repr((CREAMER_COMMIT, START_INDEX, FILTER_SIZE, CORRECT_PHOTOBLEACH, NEURON_FREQ,
                               BLACK_LIST, tuple(train))).encode()).hexdigest()[:16]
    path = DERIVED_DIR / f"training_data_{key}.pkl"
    if path.exists():
        with open(path, "rb") as fh:
            return pickle.load(fh)
    data = training_data(train)
    DERIVED_DIR.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(".tmp")
    with open(tmp, "wb") as fh:
        pickle.dump(data, fh, protocol=pickle.HIGHEST_PROTOCOL)
    tmp.replace(path)
    return data


def training_neurons() -> list[str]:
    """The model's neuron set (exact, from the preregistered training animals), standard names."""
    return [str(c) for c in training_data_cached()["cell_ids"]]


# --------------------------------------------------------------------------- metadata-only STAM validity
def _stim_inputs(meta: RecordingMeta, shape) -> np.ndarray:
    inputs = np.zeros(shape)
    ok = (meta.stim_cells != -1) & (meta.stim_cells != -2) & (meta.stim_cells != -3)
    inputs[meta.stim_frames[ok], meta.stim_cells[ok]] = 1
    return inputs


def surrogate_aligned(name: str, neurons: list[str]) -> tuple[np.ndarray, np.ndarray]:
    """Missing-data pattern of a recording after Creamer's preprocessing, from metadata only.

    A surrogate trace (0 where recorded, NaN where ``nan_mask.txt`` marks missing)
    goes through the NaN-relevant steps of ``loading_utilities.preprocess_data``:
    start-index cut, interpolation over each stimulation (-2..+2 samples), and
    the size-2 ``nan_convolve`` filter (Creamer's own function). The
    data-dependent steps that can add NaNs (failed photobleach fit -> whole
    neuron NaN; values > 5 -> NaN) cannot be reproduced without the responses
    and are skipped. Then AWCL/AWCR are removed and columns are aligned to
    ``neurons`` with Creamer's ``align_data_cell_ids``. Returns (emissions, inputs).
    Reads no response values, so it is allowed for test animals.
    """
    cm = creamer_modules()
    meta = metadata(name)
    mask = np.loadtxt(DATA_ROOT / name / "nan_mask.txt", delimiter=",").astype(bool)
    em = np.where(mask, np.nan, 0.0)
    inputs = _stim_inputs(meta, em.shape)
    em, inputs = em[START_INDEX:], inputs[START_INDEX:]
    window = np.array((-2, 3))
    for c in range(em.shape[1]):
        for s in np.where(inputs[:, c])[0]:
            data_x = window + s
            interp_x = np.arange(data_x[0], data_x[1])
            em[interp_x, c] = np.interp(interp_x, data_x, em[data_x, c])
    filt = np.ones(FILTER_SIZE) / FILTER_SIZE
    out = np.zeros((em.shape[0] - FILTER_SIZE + 1, em.shape[1]))
    for c in range(em.shape[1]):
        out[:, c] = cm.au.nan_convolve(em[:, c].copy(), filt)
    inputs = inputs[:out.shape[0]]
    d = remove_black_list({"emissions": out, "inputs": inputs, "cell_ids": list(meta.cell_ids)})
    e, i, _ = cm.lu.align_data_cell_ids([d["emissions"]], [d["inputs"]], [d["cell_ids"]], cell_ids_unique=list(neurons))
    return e[0], i[0]

