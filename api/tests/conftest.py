"""Fixtures des tests API : une application branchée sur des modèles de test.

On entraîne de vrais modèles sur des cellules synthétiques (dossier temporaire),
puis on crée l'application avec une configuration qui pointe vers ce dossier.
TestClient envoie des requêtes HTTP à l'application sans lancer de serveur.
"""

import numpy as np
import pytest
from fastapi.testclient import TestClient

from paluscope_api.core.config import Settings
from paluscope_api.main import create_app
from paluscope_core.synthetic import make_cell, to_png_bytes
from paluscope_ml.testing import build_demo_artifacts


@pytest.fixture(scope="session")
def demo(tmp_path_factory):
    return build_demo_artifacts(tmp_path_factory.mktemp("paluscope_api"))


@pytest.fixture(scope="session")
def settings(demo) -> Settings:
    return Settings(
        artifacts_dir=demo.artifacts_dir,
        processed_dir=demo.processed_dir,
        max_upload_mb=1,
        max_batch_size=5,
    )


@pytest.fixture(scope="session")
def client(settings):
    # Le bloc `with` déclenche le "lifespan" (chargement du registre de modèles).
    with TestClient(create_app(settings)) as test_client:
        yield test_client


@pytest.fixture
def empty_client(tmp_path):
    """Application sans aucun modèle entraîné."""
    settings = Settings(artifacts_dir=tmp_path / "artifacts", processed_dir=tmp_path / "data")
    with TestClient(create_app(settings)) as test_client:
        yield test_client


@pytest.fixture(scope="session")
def parasitized_png() -> bytes:
    return to_png_bytes(make_cell(True, np.random.default_rng(7)))


@pytest.fixture(scope="session")
def healthy_png() -> bytes:
    return to_png_bytes(make_cell(False, np.random.default_rng(8)))
