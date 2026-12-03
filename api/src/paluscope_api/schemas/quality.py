"""Schémas du contrôle qualité (route POST /api/v1/quality)."""

from __future__ import annotations

from enum import StrEnum

from pydantic import Field

from .base import Schema


class QualityStatusOut(StrEnum):
    """Statut de qualité technique de l'image.

    - `ACCEPTABLE` : aucun indicateur anormal.
    - `WARNING` : image exploitable, mais au moins un indicateur est limite (voir `reasons`).
    - `REJECTED` : image inexploitable. Ce n'est **pas** un résultat négatif : on ne peut
      rien conclure sur cette cellule.
    """

    ACCEPTABLE = "ACCEPTABLE"
    WARNING = "WARNING"
    REJECTED = "REJECTED"


class QualityMetricsOut(Schema):
    """Mesures brutes du contrôle qualité, calculées sur les SEULS pixels de la cellule.

    Le fond (noir dans le dataset NIH) est exclu : il fausserait l'exposition et le contraste.
    """

    width: int = Field(description="Largeur de l'image, en pixels.", examples=[151])
    height: int = Field(description="Hauteur de l'image, en pixels.", examples=[148])
    cell_pixels: int = Field(
        description="Nombre de pixels appartenant à la cellule (masque).", examples=[17536]
    )
    cell_area_fraction: float = Field(
        description="Part de l'image occupée par la cellule, entre 0 et 1.", examples=[0.785]
    )
    segmentation_method: str = Field(
        description="Méthode utilisée pour isoler la cellule : `black_background` (fond noir, "
        "format NIH), `otsu` (fond clair, seuil d'Otsu) ou `full_image` (échec : "
        "l'image entière est utilisée).",
        examples=["black_background"],
    )
    segmentation_fallback: bool = Field(
        description="`true` si la cellule n'a pas pu être isolée (mesures sur l'image entière).",
        examples=[False],
    )
    sharpness: float = Field(
        description="Netteté : variance du Laplacien à l'intérieur de la cellule (échelle "
        "0–255). Faible = image floue. Rejet sous 2, avertissement sous 4.",
        examples=[23.9],
    )
    brightness: float = Field(
        description="Luminosité moyenne de la cellule, entre 0 (noir) et 1 (blanc).",
        examples=[0.653],
    )
    contrast_rms: float = Field(
        description="Contraste RMS : écart-type du gris de la cellule (0–1). Rejet sous 0,005.",
        examples=[0.053],
    )
    contrast_michelson: float = Field(
        description="Contraste de Michelson robuste : (P99 − P1) / (P99 + P1) du gris.",
        examples=[0.28],
    )
    pct_overexposed: float = Field(
        description="Pourcentage de pixels de la cellule > 0,95 (zones brûlées).", examples=[0.0]
    )
    pct_underexposed: float = Field(
        description="Pourcentage de pixels de la cellule < 0,05 (zones bouchées).", examples=[0.0]
    )


class QualityReportOut(Schema):
    """Rapport qualité : statut, raisons lisibles et mesures."""

    status: QualityStatusOut = Field(
        description="Statut de qualité (voir le schéma de l'énumération)."
    )
    reasons: list[str] = Field(
        description="Explications en français de chaque alerte. Vide si `ACCEPTABLE`.",
        examples=[["Netteté limite (3.1 < 4.0)."]],
    )
    metrics: QualityMetricsOut = Field(description="Valeurs mesurées.")


class QualityResponse(Schema):
    """Réponse de `POST /api/v1/quality`."""

    filename: str | None = Field(
        description="Nom du fichier tel qu'envoyé par le client.",
        examples=["C101P62ThinF_IMG_20150918_151006_cell_66.png"],
    )
    sha256: str = Field(
        description="Empreinte SHA-256 du fichier reçu (64 caractères "
        "hexadécimaux) : identifie l'image sans ambiguïté."
    )
    quality: QualityReportOut = Field(description="Résultat du contrôle qualité.")
    processing_ms: float = Field(
        description="Temps de calcul côté serveur, en millisecondes.", examples=[3.3]
    )
