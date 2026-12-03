"""Fixtures des tests ml : un mini-dataset synthétique + deux modèles entraînés.

scope="session" : construit UNE fois pour toute la session de tests (quelques
secondes), puis réutilisé par tous les tests qui le demandent.
"""

import pytest

from paluscope_ml.testing import build_demo_artifacts


@pytest.fixture(scope="session")
def demo(tmp_path_factory):
    return build_demo_artifacts(tmp_path_factory.mktemp("paluscope_ml"))
