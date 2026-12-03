"""Stockage des modèles entraînés sur disque (dossier artifacts/).

Organisation :

    artifacts/
    ├── models/
    │   ├── <model_id>/
    │   │   ├── model.joblib   le Pipeline scikit-learn sérialisé
    │   │   └── card.json      la "model card" : tout ce qu'il faut savoir du modèle
    │   └── champion.json      quel modèle servir par défaut, et pourquoi
    └── runs/
        └── <run_id>.json      résumé d'un entraînement complet (les 6 modèles)

Sécurité : joblib utilise `pickle`. Charger un fichier .joblib revient à
EXÉCUTER du code Python. On ne charge donc que des modèles produits par nous,
jamais un fichier reçu de l'extérieur.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

import joblib

from .common import read_json, resolve_path, utc_now_iso, write_json

MODEL_FILE = "model.joblib"
CARD_FILE = "card.json"
CHAMPION_FILE = "champion.json"


def models_dir(artifacts_dir: str | Path) -> Path:
    return resolve_path(artifacts_dir) / "models"


def save_model(artifacts_dir: str | Path, model_id: str, model: Any, card: dict) -> Path:
    """Enregistre le modèle et sa carte dans artifacts/models/<model_id>/."""
    target = models_dir(artifacts_dir) / model_id
    target.mkdir(parents=True, exist_ok=True)
    # compress=3 : compromis taille / vitesse (une forêt aléatoire peut peser lourd).
    joblib.dump(model, target / MODEL_FILE, compress=3)
    size = (target / MODEL_FILE).stat().st_size
    card = {**card, "files": {"model": MODEL_FILE, "size_bytes": size}}
    write_json(target / CARD_FILE, card)
    return target


def load_model(artifacts_dir: str | Path, model_id: str) -> Any:
    """Recharge le Pipeline d'un modèle (voir l'avertissement de sécurité ci-dessus)."""
    return joblib.load(models_dir(artifacts_dir) / model_id / MODEL_FILE)


def load_card(artifacts_dir: str | Path, model_id: str) -> dict:
    return read_json(models_dir(artifacts_dir) / model_id / CARD_FILE)


def list_model_ids(artifacts_dir: str | Path) -> list[str]:
    """Identifiants de tous les modèles présents (dossiers contenant une card)."""
    root = models_dir(artifacts_dir)
    if not root.is_dir():
        return []
    return sorted(p.name for p in root.iterdir() if (p / CARD_FILE).is_file())


def set_champion(artifacts_dir: str | Path, model_id: str, reason: str, run_id: str) -> None:
    write_json(
        models_dir(artifacts_dir) / CHAMPION_FILE,
        {
            "model_id": model_id,
            "reason": reason,
            "run_id": run_id,
            "updated_at_utc": utc_now_iso(),
        },
    )


def get_champion(artifacts_dir: str | Path) -> dict | None:
    path = models_dir(artifacts_dir) / CHAMPION_FILE
    return read_json(path) if path.is_file() else None
