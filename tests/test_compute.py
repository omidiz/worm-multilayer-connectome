import os

from src import compute


def _square(x):
    return x * x


def test_available_cpus_positive_and_override(monkeypatch):
    assert compute.available_cpus() >= 1
    monkeypatch.setenv("WORM_N_CPUS", "3")
    assert compute.available_cpus() == 3


def test_thread_env_sets_all_vars():
    env = compute.thread_env(4)
    assert set(env) == set(compute.THREAD_ENV_VARS)
    assert all(v == "4" for v in env.values())


def test_parallel_map_matches_serial_and_keeps_order():
    items = list(range(10))
    assert compute.parallel_map(_square, items, n_workers=1) == [x * x for x in items]
    assert compute.parallel_map(_square, items, n_workers=2) == [x * x for x in items]


def test_spawn_seeds_reproducible_and_distinct():
    a = compute.spawn_seeds(0, 5)
    assert a == compute.spawn_seeds(0, 5)
    assert len(set(a)) == 5
    assert a != compute.spawn_seeds(1, 5)


def test_chunk_covers_sequence():
    parts = compute.chunk(list(range(10)), 3)
    assert [x for p in parts for x in p] == list(range(10))
    assert [len(p) for p in parts] == [4, 3, 3]


def test_deadline(monkeypatch):
    monkeypatch.delenv(compute.DEADLINE_ENV, raising=False)
    assert not compute.should_stop()
    monkeypatch.setenv(compute.DEADLINE_ENV, "0")
    assert compute.should_stop()


def test_cpu_device_when_gpu_disabled(monkeypatch):
    monkeypatch.setenv("WORM_DISABLE_GPU", "1")
    assert compute.torch_device() == "cpu"


def _blas_task(seed):
    import numpy as np

    rng = np.random.default_rng(seed)
    m = rng.normal(size=(400, 400))
    return float(np.linalg.slogdet(m @ m.T + 400 * np.eye(400))[1])


def test_parallel_map_bitwise_identical_to_serial_with_blas():
    seeds = compute.spawn_seeds(0, 4)
    assert compute.parallel_map(_blas_task, seeds, n_workers=1) == compute.parallel_map(_blas_task, seeds, n_workers=2)
