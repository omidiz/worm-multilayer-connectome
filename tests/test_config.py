from src.config import set_seed


def test_set_seed_is_reproducible():
    a = set_seed(123).normal(size=5)
    b = set_seed(123).normal(size=5)
    assert (a == b).all()
