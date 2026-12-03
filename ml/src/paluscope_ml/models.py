"""Les 6 classifieurs du cahier des charges, construits à partir des fichiers YAML.

Chaque modèle est emballé dans un `Pipeline` scikit-learn :

    Pipeline([("scaler", StandardScaler()), ("clf", <classifieur>)])

Pourquoi un Pipeline ?
  - La standardisation z = (x − μ) / σ apprend μ et σ sur les données
    d'entraînement. Dans un Pipeline, elle est ré-apprise à CHAQUE pli de
    validation croisée, sur la seule partie entraînement du pli : aucune
    information des données de validation ne "fuit" dans μ et σ.
  - Le Pipeline complet est sauvegardé d'un bloc : l'API applique
    automatiquement la même standardisation qu'à l'entraînement.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

import numpy as np
from sklearn.ensemble import HistGradientBoostingClassifier, RandomForestClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.neighbors import KNeighborsClassifier
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.svm import SVC
from sklearn.tree import DecisionTreeClassifier

from .common import load_yaml

# Nom utilisé dans les YAML → classe scikit-learn correspondante.
ESTIMATORS: dict[str, type] = {
    "logistic_regression": LogisticRegression,
    "knn": KNeighborsClassifier,
    "svm": SVC,
    "decision_tree": DecisionTreeClassifier,
    "random_forest": RandomForestClassifier,
    "gradient_boosting": HistGradientBoostingClassifier,
}

# Estimateurs acceptant un paramètre `random_state` (graine du hasard interne).
_RANDOMIZED = {"logistic_regression", "svm", "decision_tree", "random_forest", "gradient_boosting"}


@dataclass(frozen=True)
class ModelSpec:
    """Contenu d'un fichier ml/configs/models/*.yaml."""

    name: str
    display_name: str
    estimator: str
    scale: bool
    fixed_params: dict[str, Any] = field(default_factory=dict)
    param_grid: dict[str, list] = field(default_factory=dict)
    final_params: dict[str, Any] = field(default_factory=dict)
    search_max_samples: int | None = None
    source_file: str = ""


def load_model_spec(path: str | Path) -> ModelSpec:
    """Lit et valide un fichier de configuration de modèle."""
    raw = load_yaml(path)
    if raw["estimator"] not in ESTIMATORS:
        raise ValueError(
            f"Estimateur inconnu '{raw['estimator']}' dans {path}. "
            f"Choix possibles : {sorted(ESTIMATORS)}"
        )
    return ModelSpec(
        name=raw["name"],
        display_name=raw.get("display_name", raw["name"]),
        estimator=raw["estimator"],
        scale=bool(raw.get("scale", False)),
        fixed_params=raw.get("fixed_params") or {},
        param_grid=raw.get("param_grid") or {},
        final_params=raw.get("final_params") or {},
        search_max_samples=raw.get("search_max_samples"),
        source_file=str(path),
    )


def build_pipeline(
    spec: ModelSpec, params: dict[str, Any] | None = None, final: bool = False, seed: int = 42
) -> Pipeline:
    """Construit le Pipeline [standardisation] → classifieur.

    params : hyperparamètres choisis (ex. {"C": 1.0}), qui s'ajoutent à fixed_params.
    final  : True pour le modèle définitif (ajoute final_params, ex. probability=True).
    """
    kwargs: dict[str, Any] = {**spec.fixed_params, **(params or {})}
    if final:
        kwargs.update(spec.final_params)
    if spec.estimator in _RANDOMIZED:
        kwargs.setdefault("random_state", seed)
    classifier = ESTIMATORS[spec.estimator](**kwargs)

    steps: list[tuple[str, Any]] = []
    if spec.scale:
        steps.append(("scaler", StandardScaler()))
    steps.append(("clf", classifier))
    return Pipeline(steps)


def grid_for_pipeline(spec: ModelSpec) -> dict[str, list]:
    """Préfixe les hyperparamètres par "clf__" (syntaxe Pipeline de scikit-learn).

    Dans un Pipeline, le paramètre C de l'étape nommée "clf" s'écrit "clf__C".
    """
    return {f"clf__{key}": values for key, values in spec.param_grid.items()}


def strip_prefix(params: dict[str, Any]) -> dict[str, Any]:
    """Inverse de grid_for_pipeline : {"clf__C": 1} → {"C": 1}."""
    return {key.split("__", 1)[1]: value for key, value in params.items()}


def predict_scores(model: Pipeline, X: np.ndarray) -> np.ndarray:
    """Probabilité estimée de la classe 1 (parasitée) pour chaque ligne de X."""
    return model.predict_proba(X)[:, 1]
