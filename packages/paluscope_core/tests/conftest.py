"""Fixtures partagées par les tests de paluscope_core.

Une "fixture" pytest est un objet préparé avant un test et passé en argument :
    def test_x(healthy_cell): ...   ← pytest appelle la fixture healthy_cell()
"""

import numpy as np
import pytest

from paluscope_core.synthetic import make_cell


@pytest.fixture
def rng() -> np.random.Generator:
    return np.random.default_rng(123)


@pytest.fixture
def healthy_cell(rng) -> np.ndarray:
    """Globule synthétique sain : disque rose uniforme sur fond noir."""
    return make_cell(parasitized=False, rng=rng)


@pytest.fixture
def parasitized_cell() -> np.ndarray:
    """Globule synthétique avec au moins une tache violette bien visible."""
    rng = np.random.default_rng(7)
    return make_cell(parasitized=True, rng=rng)
