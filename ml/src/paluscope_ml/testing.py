"""Aide aux tests : produit, dans un dossier temporaire, un dataset + des modèles.

Utilisé par ml/tests et api/tests. On exécute la VRAIE chaîne
(build_dataset puis train) sur un mini-dataset de cellules synthétiques :
les tests vérifient ainsi le code réel, de bout en bout, en quelques secondes.

Les modèles produits ici n'ont aucune valeur scientifique (données artificielles).
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

import yaml

from paluscope_core.synthetic import write_synthetic_nih_dataset

from . import train
from .build_dataset import build


@dataclass(frozen=True)
class DemoArtifacts:
    root: Path
    processed_dir: Path  # contient nih_malaria/manifest.json
    artifacts_dir: Path  # contient models/<id>/...
    manifest: dict


def build_demo_artifacts(root: Path, models: tuple[str, ...] = ("logreg", "tree")) -> DemoArtifacts:
    """Construit un mini-dataset synthétique puis entraîne `models` dessus."""
    raw = write_synthetic_nih_dataset(
        root / "raw", n_infected_patients=10, n_healthy_patients=5, cells_per_class=6, seed=0
    )
    processed = root / "processed"
    manifest = build(
        {
            "dataset_id": "nih_malaria",
            "classes": [
                {"name": "Parasitized", "dir": str(raw / "Parasitized"), "label": 1},
                {"name": "Uninfected", "dir": str(raw / "Uninfected"), "label": 0},
            ],
            "output_dir": str(processed / "nih_malaria"),
            "split": {
                "group_column": "patient_id",
                "seed": 0,
                "ratios": {"train": 0.7, "val": 0.15, "test": 0.15},
            },
            "workers": 1,
        }
    )

    artifacts = root / "artifacts"
    config_path = root / "training.yaml"
    config_path.write_text(
        yaml.safe_dump(
            {
                "dataset_dir": str(processed / "nih_malaria"),
                "artifacts_dir": str(artifacts),
                "models": [f"ml/configs/models/{name}.yaml" for name in models],
                "cross_validation": {"n_splits": 3, "scoring": "roc_auc"},
                "threshold_method": "youden",
                "champion_metric": "roc_auc",
                "seed": 0,
                "n_jobs": 1,
                "verbose": 0,
            }
        ),
        encoding="utf-8",
    )
    train.main(["--config", str(config_path)])
    return DemoArtifacts(
        root=root, processed_dir=processed, artifacts_dir=artifacts, manifest=manifest
    )
