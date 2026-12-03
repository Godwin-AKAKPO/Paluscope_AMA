"""Registre des modèles disponibles pour l'API.

Au démarrage, l'API lit toutes les model cards (petits fichiers JSON) présentes
dans artifacts/models/. Les modèles eux-mêmes (fichiers .joblib, parfois
lourds) ne sont chargés en mémoire qu'à leur première utilisation, puis gardés
en cache : c'est le "chargement paresseux" (lazy loading).

Compatibilité : un modèle a appris sur des features calculées par une version
précise du code (feature_version). Si le code des features a changé depuis,
les nombres produits ne veulent plus dire la même chose pour lui. Un tel
modèle est listé, mais marqué `compatible = False` et refusé en prédiction.
"""

from __future__ import annotations

import logging
import threading
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from paluscope_core.features import FEATURE_VERSION
from paluscope_ml import model_store

from ..core.errors import ApiError

logger = logging.getLogger("paluscope_api")


@dataclass
class ModelEntry:
    """Un modèle connu de l'API : sa carte, et son Pipeline une fois chargé."""

    model_id: str
    card: dict[str, Any]
    pipeline: Any | None = None

    @property
    def compatible(self) -> bool:
        return self.card.get("feature_version") == FEATURE_VERSION

    @property
    def threshold(self) -> float:
        return float(self.card["threshold"]["value"])

    @property
    def feature_names(self) -> list[str]:
        return list(self.card["feature_names"])


@dataclass
class ModelRegistry:
    artifacts_dir: Path
    preferred_default: str | None = None
    entries: dict[str, ModelEntry] = field(default_factory=dict)
    champion_id: str | None = None
    # Verrou : deux requêtes simultanées ne doivent pas charger le même fichier deux fois.
    _lock: threading.Lock = field(default_factory=threading.Lock, repr=False)

    def refresh(self) -> None:
        """(Re)lit les cartes et le champion depuis le disque."""
        entries: dict[str, ModelEntry] = {}
        for model_id in model_store.list_model_ids(self.artifacts_dir):
            try:
                entries[model_id] = ModelEntry(
                    model_id, model_store.load_card(self.artifacts_dir, model_id)
                )
            except (OSError, ValueError) as exc:  # carte illisible : on l'ignore, on le signale
                logger.warning("Model card illisible pour %s : %s", model_id, exc)
        self.entries = entries
        champion = model_store.get_champion(self.artifacts_dir)
        self.champion_id = champion["model_id"] if champion else None
        logger.info("%d modèle(s) trouvé(s) ; champion = %s", len(entries), self.champion_id)

    @property
    def default_id(self) -> str | None:
        """Modèle servi quand le client ne précise rien : configuration, sinon champion."""
        if self.preferred_default and self.preferred_default in self.entries:
            return self.preferred_default
        return self.champion_id if self.champion_id in self.entries else None

    def get(self, model_id: str | None = None, load: bool = True) -> ModelEntry:
        """Renvoie le modèle demandé (ou celui par défaut), chargé et prêt à prédire."""
        target = model_id or self.default_id
        if target is None:
            raise ApiError(
                503,
                "NO_MODEL_AVAILABLE",
                "Aucun modèle entraîné n'est disponible. Lancer `make train`.",
            )
        entry = self.entries.get(target)
        if entry is None:
            raise ApiError(
                404,
                "MODEL_NOT_FOUND",
                f"Aucun modèle avec l'identifiant '{target}'.",
                {"available": sorted(self.entries)},
            )
        if load:
            if not entry.compatible:
                raise ApiError(
                    409,
                    "MODEL_INCOMPATIBLE",
                    "Ce modèle a été entraîné avec une autre version des features : il doit "
                    "être ré-entraîné.",
                    {
                        "model_feature_version": entry.card.get("feature_version"),
                        "server_feature_version": FEATURE_VERSION,
                    },
                )
            with self._lock:
                if entry.pipeline is None:
                    entry.pipeline = model_store.load_model(self.artifacts_dir, target)
        return entry
