"""Schémas des prédictions (routes POST /api/v1/predictions/...)."""

from __future__ import annotations

from enum import StrEnum

from pydantic import Field

from .base import Schema
from .quality import QualityReportOut


class Decision(StrEnum):
    """Conclusion renvoyée pour une cellule.

    - `PARASITE_SUSPECTE` : probabilité ≥ seuil du modèle.
    - `AUCUN_PARASITE_DETECTE` : probabilité < seuil du modèle.
    - `NON_INTERPRETABLE` : qualité `REJECTED`, aucune probabilité n'est calculée.

    Vocabulaire volontairement prudent : PaluScope SIGNALE une suspicion à un lecteur
    humain ; il ne pose jamais de diagnostic.
    """

    PARASITE_SUSPECTE = "PARASITE_SUSPECTE"
    AUCUN_PARASITE_DETECTE = "AUCUN_PARASITE_DETECTE"
    NON_INTERPRETABLE = "NON_INTERPRETABLE"


class ChromatinOut(Schema):
    """Taches de chromatine détectées : ce que le système a « vu » dans la cellule.

    Une tache est un groupe de pixels nettement plus sombres que la médiane du globule
    (seuil robuste : médiane de L* − max(3 × 1,4826 × MAD, 8)). Sous coloration de Giemsa,
    la chromatine du parasite apparaît ainsi.
    """

    n_blobs: int = Field(
        description="Nombre de taches sombres retenues (≥ 3 pixels chacune).", examples=[7]
    )
    area_ratio: float = Field(
        description="Surface totale des taches / surface de la cellule.", examples=[0.031]
    )
    blob_areas_px: list[int] = Field(
        description="Aire de chaque tache, en pixels.", examples=[[312, 98, 41, 12, 7, 5, 3]]
    )
    lightness_median: float = Field(
        description="Médiane de la clarté L* (0 = noir, 100 = blanc) à l'intérieur de la cellule.",
        examples=[73.4],
    )
    lightness_threshold: float = Field(
        description="Seuil de clarté L* sous lequel un pixel est compté comme chromatine.",
        examples=[62.8],
    )


class ModelRef(Schema):
    """Identifie le modèle qui a produit un résultat (traçabilité)."""

    model_id: str = Field(
        description="Identifiant unique : `<algorithme>-<date UTC>`.",
        examples=["gradient_boosting-20261129_135559"],
    )
    display_name: str = Field(
        description="Nom lisible de l'algorithme.", examples=["Gradient Boosting"]
    )
    feature_version: str = Field(
        description="Version du calcul des features utilisée à l'entraînement.", examples=["2.0.0"]
    )


class PredictionOut(Schema):
    """Sortie du classifieur et décision."""

    probability_parasitized: float | None = Field(
        description="Probabilité estimée que la cellule soit parasitée, entre 0 et 1. "
        "`null` si la qualité est `REJECTED`.",
        examples=[0.9994],
    )
    threshold: float = Field(
        description="Seuil de décision du modèle, choisi sur la partition de validation "
        "(indice de Youden).",
        examples=[0.409],
    )
    decision: Decision = Field(description="Conclusion (voir le schéma de l'énumération).")
    model: ModelRef = Field(description="Modèle utilisé.")


class CellAnalysisResponse(Schema):
    """Analyse complète d'UNE cellule.

    Ordre de lecture recommandé : `quality.status` → `warnings` → `prediction.decision`
    → `prediction.probability_parasitized`.
    """

    filename: str | None = Field(
        description="Nom du fichier tel qu'envoyé par le client.",
        examples=["C101P62ThinF_IMG_20150918_151006_cell_66.png"],
    )
    sha256: str = Field(description="Empreinte SHA-256 du fichier reçu.")
    quality: QualityReportOut = Field(description="Contrôle qualité de l'image.")
    prediction: PredictionOut = Field(description="Probabilité et décision du modèle.")
    chromatin: ChromatinOut = Field(description="Taches de chromatine détectées.")
    warnings: list[str] = Field(
        description="Réserves à lire AVANT d'interpréter le résultat : qualité limite, "
        "features non calculables.",
        examples=[[]],
    )
    features: dict[str, float] | None = Field(
        default=None,
        description="Valeurs des 78 features (nom → valeur), seulement si "
        "`include_features=true`. Voir `GET /api/v1/features` pour leur sens.",
    )
    processing_ms: float = Field(
        description="Temps de calcul côté serveur, en millisecondes.", examples=[32.5]
    )
    disclaimer: str = Field(description="Rappel : aide à la lecture, pas un diagnostic.")


class BatchItemError(Schema):
    """Erreur propre à UNE image d'un lot (les autres images sont quand même analysées)."""

    filename: str | None = Field(description="Nom du fichier en erreur.", examples=["notes.txt"])
    code: str = Field(
        description="Code d'erreur stable (mêmes codes que les erreurs HTTP).",
        examples=["UNSUPPORTED_IMAGE"],
    )
    message: str = Field(
        description="Explication en français.",
        examples=["Fichier image illisible : cannot identify image file"],
    )


class BatchItem(Schema):
    """Résultat d'une image du lot : exactement l'un des deux champs `result` / `error`."""

    index: int = Field(
        description="Position de l'image dans la requête (à partir de 0).", examples=[0]
    )
    result: CellAnalysisResponse | None = Field(
        default=None, description="Analyse, si l'image est lisible."
    )
    error: BatchItemError | None = Field(
        default=None, description="Erreur, si l'image n'a pas pu être lue."
    )


class BatchSummary(Schema):
    """Décompte des résultats du lot."""

    n_images: int = Field(description="Nombre d'images reçues.", examples=[2])
    n_errors: int = Field(description="Images en erreur (illisibles, trop grandes…).", examples=[1])
    n_parasite_suspecte: int = Field(description="Décisions `PARASITE_SUSPECTE`.", examples=[1])
    n_aucun_parasite: int = Field(description="Décisions `AUCUN_PARASITE_DETECTE`.", examples=[0])
    n_non_interpretable: int = Field(description="Décisions `NON_INTERPRETABLE`.", examples=[0])


class BatchResponse(Schema):
    """Réponse de `POST /api/v1/predictions/batch`."""

    model: ModelRef = Field(description="Modèle utilisé pour tout le lot.")
    summary: BatchSummary = Field(description="Décompte par décision.")
    items: list[BatchItem] = Field(description="Un élément par image, dans l'ordre d'envoi.")
    disclaimer: str = Field(description="Rappel : aide à la lecture, pas un diagnostic.")
