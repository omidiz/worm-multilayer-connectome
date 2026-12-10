"""Neuron-name standardisation and the test-set lock (no data files needed except where marked)."""

from __future__ import annotations

import pytest

from src.data.celegans import lock, names


@pytest.fixture
def fake_302(monkeypatch):
    neurons = ("AVAL", "AVAR", "AS1", "VC4", "DB1", "DB3", "IL2DL")
    monkeypatch.setattr(names, "neurons_302", lambda: neurons)
    return neurons


def test_standard_name_conversions(fake_302):
    assert names.standard_name("AVAL") == "AVAL"
    assert names.standard_name(" 'avar' ") == "AVAR"
    assert names.standard_name("AS01") == "AS1"
    assert names.standard_name("VC04") == "VC4"
    assert names.standard_name("DB1/3") == "DB1"
    assert names.standard_name("DB3/1") == "DB3"


def test_standard_name_rejects_uncertain_or_unknown(fake_302):
    for raw in ("", None, "AVA", "AIY?", "merge", "0.8", "IL2D"):
        assert names.standard_name(raw) is None


def test_standardize_all_reports_bad_labels(fake_302):
    std, bad = names.standardize_all(["AVAL", "AVA", "", "AS01"])
    assert std == ["AVAL", None, None, "AS1"]
    assert bad == ["AVA"]


def test_lock_blocks_until_unlock_file(tmp_path, monkeypatch):
    monkeypatch.setattr(lock, "unlock_file", lambda: tmp_path / "prereg" / "unlock.json")
    assert not lock.is_unlocked()
    with pytest.raises(lock.TestDataLocked):
        lock.require_unlocked("test animal X")
    (tmp_path / "prereg").mkdir()
    (tmp_path / "prereg" / "unlock.json").write_text("{}")
    assert lock.is_unlocked()
    lock.require_unlocked("test animal X")  # no error


def test_creamer_raw_traces_refuses_test_animals(monkeypatch, tmp_path):
    from src.data.celegans import creamer

    monkeypatch.setattr(lock, "unlock_file", lambda: tmp_path / "unlock.json")
    monkeypatch.setattr(creamer, "train_test_names", lambda: (["train_a"], ["test_b"]))
    with pytest.raises(lock.TestDataLocked):
        creamer.raw_traces("test_b")


@pytest.mark.skipif(not (names.RIPOLL_DIR / "Scripts & data" / "26012022_num_neuronID.txt").exists(),
                    reason="needs data/celegans/ripoll2023_repo (scripts/download_data.py)")
def test_neurons_302_real_file():
    n = names.neurons_302()
    assert len(n) == 302 and len(set(n)) == 302
    assert "AS1" in n and "AS01" not in n
