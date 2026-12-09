import pytest

from src import checkpoint


def test_save_load_roundtrip(tmp_path):
    assert checkpoint.load(tmp_path) is None
    checkpoint.save(tmp_path, {"it": 3, "w": [1.0, 2.0]}, {"iteration": 3, "model": "M0"})
    state, meta = checkpoint.load(tmp_path, expect={"model": "M0"})
    assert state == {"it": 3, "w": [1.0, 2.0]}
    assert meta["iteration"] == 3
    assert not list(tmp_path.glob("*.tmp"))


def test_load_refuses_other_job(tmp_path):
    checkpoint.save(tmp_path, 1, {"model": "M0"})
    with pytest.raises(ValueError):
        checkpoint.load(tmp_path, expect={"model": "M1"})
