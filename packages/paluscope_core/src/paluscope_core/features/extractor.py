"""Extracteur unique : image RGB d'une cellule → vecteur de features.

C'est LA fonction appelée à la fois :
  - par `ml` pour construire le dataset d'entraînement ;
  - par l'API pour analyser une image envoyée par un utilisateur.
Toute modification du calcul doit donc s'accompagner d'une nouvelle valeur de
FEATURE_VERSION : chaque modèle enregistre la version avec laquelle il a été
entraîné, et l'API refuse de servir un modèle dont la version ne correspond pas.

Ordre des étapes :
    1. segmentation de la cellule          (segmentation.segment_cell)
    2. détection de la chromatine          (segmentation.detect_chromatin)
    3. géométrie, couleur, texture, gradients, chromatine
    4. contrôle d'intégrité : toute valeur non finie (NaN, ±∞) est remplacée
       par 0 et comptée, pour ne jamais transmettre de NaN à scikit-learn.
"""

from __future__ import annotations

from dataclasses import dataclass
from functools import lru_cache

import numpy as np

from ..segmentation import CellSegmentation, ChromatinDetection, detect_chromatin, segment_cell
from .chromatin import compute_chromatin_features
from .colorimetric import compute_colorimetric_features
from .geometric import compute_geometric_features
from .gradients import compute_gradient_features, compute_hog_features
from .texture import compute_glcm_features, compute_lbp_features, prepare_cell_gray

# Version du CALCUL des features (et non du package). À incrémenter dès qu'une
# formule, un paramètre ou la liste des features change.
#   2.0.0 : calcul restreint à la cellule (masque), famille chrom_ ajoutée.
FEATURE_VERSION = "2.0.0"


@dataclass(frozen=True)
class FeatureExtraction:
    """Résultat complet de l'extraction (features + objets intermédiaires utiles)."""

    values: dict[str, float]  # nom de feature → valeur (ordre stable)
    segmentation: CellSegmentation  # masque de la cellule
    chromatin: ChromatinDetection  # taches de chromatine détectées
    n_non_finite: int  # nombre de valeurs NaN/∞ remplacées par 0


def extract_features(rgb: np.ndarray, seg: CellSegmentation | None = None) -> FeatureExtraction:
    """Calcule toutes les features d'une image de cellule (RGB uint8, H×W×3)."""
    seg = seg if seg is not None else segment_cell(rgb)
    mask = seg.mask
    chromatin = detect_chromatin(rgb, mask)
    gray8, cropped_mask = prepare_cell_gray(rgb, mask)

    values: dict[str, float] = {}
    values.update(compute_geometric_features(mask))
    values.update(compute_colorimetric_features(rgb, mask))
    values.update(compute_glcm_features(gray8))
    values.update(compute_lbp_features(gray8, cropped_mask))
    values.update(compute_gradient_features(gray8, cropped_mask))
    values.update(compute_hog_features(gray8))
    values.update(compute_chromatin_features(rgb, mask, chromatin))

    n_bad = 0
    for key, val in values.items():
        if not np.isfinite(val):
            values[key] = 0.0
            n_bad += 1

    return FeatureExtraction(
        values=values, segmentation=seg, chromatin=chromatin, n_non_finite=n_bad
    )


def _synthetic_cell() -> np.ndarray:
    """Petit globule artificiel (disque rose sur fond noir, avec une tache violette)."""
    size = 80
    yy, xx = np.mgrid[:size, :size]
    img = np.zeros((size, size, 3), dtype=np.uint8)
    disk = (yy - 40) ** 2 + (xx - 40) ** 2 <= 30**2
    img[disk] = (200, 150, 170)
    img[(yy - 35) ** 2 + (xx - 45) ** 2 <= 4**2] = (90, 40, 120)
    rng = np.random.default_rng(0)
    noise = rng.integers(-6, 7, size=img.shape)
    img[disk] = np.clip(img[disk].astype(int) + noise[disk], 0, 255).astype(np.uint8)
    return img


@lru_cache(maxsize=1)
def feature_names() -> tuple[str, ...]:
    """Liste ORDONNÉE des noms de features produits par `extract_features`.

    Obtenue en appliquant l'extracteur à une cellule synthétique : la liste est
    ainsi toujours exactement celle du code, sans risque d'oubli dans une liste
    écrite à la main. Résultat mis en cache (calculé une seule fois).
    """
    return tuple(extract_features(_synthetic_cell()).values.keys())


# Description de chaque famille, exposée par l'API (GET /features).
FEATURE_FAMILIES: dict[str, dict[str, str]] = {
    "geom_": {
        "family": "Géométrie",
        "description": "Forme du masque de la cellule : aire, périmètre, circularité 4πA/P², "
        "excentricité, solidité, étendue, rapport des axes. En pixels : "
        "dépend du grossissement.",
    },
    "color_": {
        "family": "Couleur",
        "description": "Moyennes et écarts-types RGB, HSV (teinte en moyenne circulaire), "
        "L*a*b*, et ratios de canaux, calculés sur la cellule seule.",
    },
    "hist_": {
        "family": "Histogramme du gris",
        "description": "Percentiles, écart interquartile, asymétrie et aplatissement de la "
        "distribution des intensités de la cellule.",
    },
    "glcm_": {
        "family": "Texture GLCM (Haralick)",
        "description": "Contraste, dissimilarité, homogénéité, énergie et corrélation de la "
        "matrice de co-occurrence, moyennés sur 4 directions, distances 1 et 3.",
    },
    "lbp_": {
        "family": "Texture LBP",
        "description": "Histogramme des 10 motifs binaires locaux 'uniform' (P=8, R=1) et "
        "son entropie de Shannon.",
    },
    "grad_": {
        "family": "Gradients",
        "description": "Statistiques de la norme du gradient de Sobel à l'intérieur de la "
        "cellule (force des contours internes).",
    },
    "hog_": {
        "family": "HOG",
        "description": "Part moyenne des contours dans chacune des 8 orientations "
        "(image ramenée à 64×64, blocs 2×2 de cellules 16×16).",
    },
    "chrom_": {
        "family": "Chromatine",
        "description": "Taches nettement plus sombres que la médiane du globule (seuil "
        "robuste médiane − 3·1.4826·MAD sur L*) : nombre, surface, écarts "
        "de clarté et de couleur. Signature directe du parasite.",
    },
}


def family_of(feature_name: str) -> str:
    """Renvoie le préfixe de famille d'une feature (ex. 'glcm_contrast_d1' → 'glcm_')."""
    for prefix in FEATURE_FAMILIES:
        if feature_name.startswith(prefix):
            return prefix
    return "other"
