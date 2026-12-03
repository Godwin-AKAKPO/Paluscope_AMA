"""Analyse d'une cellule : la chaîne complète exécutée pour chaque image reçue.

    image RGB
      │ 1. segmentation de la cellule            (paluscope_core.segmentation)
      │ 2. contrôle qualité                      (paluscope_core.quality)
      │ 3. features (dont chromatine)            (paluscope_core.features)
      │ 4. vecteur ordonné comme à l'entraînement (feature_names de la model card)
      │ 5. probabilité via le Pipeline           (standardisation + classifieur)
      ▼ 6. décision avec le seuil du modèle

Règles de décision :
  - qualité REJECTED  → NON_INTERPRETABLE, aucune probabilité n'est renvoyée
    (une image inexploitable n'est ni positive ni négative) ;
  - sinon : probabilité ≥ seuil → PARASITE_SUSPECTE, sinon AUCUN_PARASITE_DETECTE.
"""

from __future__ import annotations

import time

import numpy as np

from paluscope_core.features import extract_features
from paluscope_core.quality import QualityStatus, assess_quality

from ..schemas.predictions import (
    CellAnalysisResponse,
    ChromatinOut,
    Decision,
    ModelRef,
    PredictionOut,
)
from ..schemas.quality import QualityReportOut
from .images import DecodedImage
from .model_registry import ModelEntry

DISCLAIMER = (
    "PaluScope est un prototype de recherche et de formation. Ce résultat est une aide à "
    "la lecture destinée à un microscopiste ; il ne constitue pas un diagnostic clinique."
)


def model_ref(entry: ModelEntry) -> ModelRef:
    return ModelRef(
        model_id=entry.model_id,
        display_name=entry.card["display_name"],
        feature_version=entry.card["feature_version"],
    )


def analyze_cell(
    image: DecodedImage, entry: ModelEntry, include_features: bool = False
) -> CellAnalysisResponse:
    """Exécute toute la chaîne sur une image décodée avec le modèle `entry`."""
    started = time.perf_counter()
    rgb = image.rgb

    extraction = extract_features(rgb)  # étapes 1 et 3
    report = assess_quality(rgb, seg=extraction.segmentation)  # étape 2

    warnings: list[str] = []
    if report.status == QualityStatus.WARNING:
        warnings.extend(f"Qualité : {r}" for r in report.reasons)
    if extraction.n_non_finite:
        warnings.append(
            f"{extraction.n_non_finite} feature(s) non calculable(s), remplacée(s) par 0."
        )

    if report.status == QualityStatus.REJECTED:
        probability = None
        decision = Decision.NON_INTERPRETABLE
    else:
        # Étape 4 : l'ordre des colonnes DOIT être celui de l'entraînement.
        x = np.array([[extraction.values[name] for name in entry.feature_names]], dtype=np.float64)
        # Étape 5 : predict_proba renvoie [[P(saine), P(parasitée)]].
        probability = float(entry.pipeline.predict_proba(x)[0, 1])
        decision = (
            Decision.PARASITE_SUSPECTE
            if probability >= entry.threshold
            else Decision.AUCUN_PARASITE_DETECTE
        )

    chrom = extraction.chromatin
    cell_pixels = max(int(extraction.segmentation.mask.sum()), 1)
    return CellAnalysisResponse(
        filename=image.filename,
        sha256=image.sha256,
        quality=QualityReportOut.model_validate(report.to_dict()),
        prediction=PredictionOut(
            probability_parasitized=probability,
            threshold=entry.threshold,
            decision=decision,
            model=model_ref(entry),
        ),
        chromatin=ChromatinOut(
            n_blobs=chrom.n_blobs,
            area_ratio=float(chrom.mask.sum()) / cell_pixels,
            blob_areas_px=[int(a) for a in chrom.blob_areas],
            lightness_median=round(chrom.l_median, 3),
            lightness_threshold=round(chrom.l_threshold, 3),
        ),
        warnings=warnings,
        features=dict(extraction.values) if include_features else None,
        processing_ms=round((time.perf_counter() - started) * 1000, 2),
        disclaimer=DISCLAIMER,
    )
