"""Petits utilitaires partagés par les scripts de ml/ (aucune logique scientifique ici)."""

from __future__ import annotations

import json
import platform
from datetime import UTC, datetime
from importlib import metadata
from pathlib import Path
from typing import Any

import numpy as np
import yaml

# Racine du dépôt : ml/src/paluscope_ml/common.py → remonter de 3 niveaux.
REPO_ROOT = Path(__file__).resolve().parents[3]


def resolve_path(path: str | Path) -> Path:
    """Chemin absolu : un chemin relatif est interprété depuis la racine du dépôt.

    Ainsi les commandes fonctionnent quel que soit le dossier d'où on les lance.
    """
    p = Path(path)
    return p if p.is_absolute() else (REPO_ROOT / p)


def load_yaml(path: str | Path) -> dict[str, Any]:
    """Lit un fichier YAML de configuration et renvoie un dictionnaire."""
    with open(resolve_path(path), encoding="utf-8") as handle:
        return yaml.safe_load(handle) or {}


def _json_default(obj: Any) -> Any:
    """Convertit les types NumPy / Path, que le module json ne sait pas écrire."""
    if isinstance(obj, np.integer):
        return int(obj)
    if isinstance(obj, np.floating):
        return float(obj)
    if isinstance(obj, np.ndarray):
        return obj.tolist()
    if isinstance(obj, Path):
        return str(obj)
    raise TypeError(f"Type non sérialisable en JSON : {type(obj)}")


def write_json(path: str | Path, payload: Any) -> Path:
    """Écrit un JSON lisible (indenté, accents conservés), en créant les dossiers."""
    p = resolve_path(path)
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(
        json.dumps(payload, indent=2, ensure_ascii=False, default=_json_default),
        encoding="utf-8",
    )
    return p


def read_json(path: str | Path) -> Any:
    return json.loads(resolve_path(path).read_text(encoding="utf-8"))


def utc_now_iso() -> str:
    """Date/heure UTC au format ISO 8601, ex. 2026-11-29T14:03:12+00:00."""
    return datetime.now(UTC).isoformat(timespec="seconds")


def utc_stamp() -> str:
    """Horodatage compact pour nommer des fichiers, ex. 20261129_140312."""
    return datetime.now(UTC).strftime("%Y%m%d_%H%M%S")


def environment_versions() -> dict[str, str]:
    """Versions exactes de Python et des bibliothèques clés (reproductibilité)."""
    versions = {"python": platform.python_version(), "platform": platform.platform()}
    for pkg in (
        "numpy",
        "scipy",
        "pandas",
        "scikit-learn",
        "scikit-image",
        "opencv-python-headless",
        "paluscope-core",
    ):
        try:
            versions[pkg] = metadata.version(pkg)
        except metadata.PackageNotFoundError:
            versions[pkg] = "non installé"
    return versions
