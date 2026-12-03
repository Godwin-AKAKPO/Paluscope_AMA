"""Configuration de l'API, lue depuis les variables d'environnement (ou un fichier .env).

pydantic-settings fait correspondre chaque attribut à une variable préfixée :
    artifacts_dir   ⇐  PALUSCOPE_ARTIFACTS_DIR
    max_upload_mb   ⇐  PALUSCOPE_MAX_UPLOAD_MB
    …
Les valeurs sont validées et converties (ex. "10" → int 10) au démarrage : une
configuration invalide empêche l'API de démarrer, au lieu de planter plus tard.
"""

from __future__ import annotations

from functools import lru_cache
from pathlib import Path

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict

from paluscope_ml.common import REPO_ROOT, resolve_path


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_prefix="PALUSCOPE_",
        env_file=REPO_ROOT / ".env",  # fichier optionnel ; ignoré s'il n'existe pas
        extra="ignore",
    )

    artifacts_dir: Path = Field(
        default=Path("artifacts"),
        description="Dossier des modèles entraînés (relatif à la racine du dépôt).",
    )
    processed_dir: Path = Field(
        default=Path("data/processed"),
        description="Dossier des datasets construits (manifest.json par dataset).",
    )
    default_model_id: str | None = Field(
        default=None,
        description="Modèle servi par défaut. None = le champion de l'entraînement.",
    )
    max_upload_mb: float = Field(default=10.0, gt=0, description="Taille max d'une image (Mo).")
    max_batch_size: int = Field(default=50, ge=1, description="Nombre max d'images par lot.")
    cors_origins: list[str] = Field(
        default_factory=list,
        description="Origines web autorisées (futur frontend), ex. ['http://localhost:5173'].",
    )

    @property
    def artifacts_path(self) -> Path:
        return resolve_path(self.artifacts_dir)

    @property
    def processed_path(self) -> Path:
        return resolve_path(self.processed_dir)

    @property
    def max_upload_bytes(self) -> int:
        return int(self.max_upload_mb * 1024 * 1024)


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    """Instance unique de la configuration (lue une seule fois)."""
    return Settings()
