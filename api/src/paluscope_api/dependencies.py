"""Dépendances injectées dans les routes (mécanisme `Depends` de FastAPI).

Une route déclare ce dont elle a besoin :

    def list_models(registry: ModelRegistry = Depends(get_registry)): ...

et FastAPI appelle `get_registry` pour lui fournir l'objet. Avantages :
  - les routes ne vont pas chercher elles-mêmes des variables globales ;
  - les tests peuvent remplacer une dépendance (app.dependency_overrides).
"""

from __future__ import annotations

from typing import Annotated

from fastapi import Depends, Request

from .core.config import Settings, get_settings
from .services.model_registry import ModelRegistry


def get_registry(request: Request) -> ModelRegistry:
    """Le registre de modèles créé au démarrage de l'application (voir main.lifespan)."""
    return request.app.state.registry


def get_app_settings(request: Request) -> Settings:
    """La configuration utilisée par CETTE application (utile quand les tests en créent une)."""
    return getattr(request.app.state, "settings", None) or get_settings()


# Raccourcis de typage : `registry: RegistryDep` équivaut à `= Depends(get_registry)`.
RegistryDep = Annotated[ModelRegistry, Depends(get_registry)]
SettingsDep = Annotated[Settings, Depends(get_app_settings)]
