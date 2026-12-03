"""Petits schémas réutilisés par plusieurs réponses."""

from __future__ import annotations

from pydantic import Field

from .base import Schema


class SplitCounts(Schema):
    """Un effectif par partition (cellules ou patients)."""

    train: int = Field(description="Partition d'entraînement.", examples=[19736])
    val: int = Field(
        description="Partition de validation (seuil, choix du champion).", examples=[4467]
    )
    test: int = Field(description="Partition de test (résultats rapportés).", examples=[3355])


class SplitRates(Schema):
    """Une proportion par partition (entre 0 et 1)."""

    train: float = Field(description="Partition d'entraînement.", examples=[0.512])
    val: float = Field(description="Partition de validation.", examples=[0.536])
    test: float = Field(description="Partition de test.", examples=[0.384])
