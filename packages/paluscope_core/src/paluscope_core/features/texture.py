"""Features de texture : l'ORGANISATION SPATIALE des intensités (`glcm_`, `lbp_`).

La couleur moyenne ne dit pas COMMENT les pixels sont arrangés. Une cellule
saine est lisse ; une cellule parasitée contient des structures (anneau,
points de chromatine, pigment) qui créent des motifs locaux.

Préparation commune — `prepare_cell_gray`
  1. on recadre l'image sur la boîte englobante de la cellule ;
  2. on remplace les pixels du fond par la médiane du gris de la cellule.
  Ainsi, le fond noir ne crée pas de "texture" artificielle au bord du globule.

GLCM (Gray-Level Co-occurrence Matrix, Haralick 1973)
  P(i, j | d, θ) = fréquence à laquelle un pixel de niveau i a, à la distance d
  dans la direction θ, un voisin de niveau j. On en tire :
    contrast      Σ P(i,j)·(i−j)²        grand si voisins très différents
    dissimilarity Σ P(i,j)·|i−j|
    homogeneity   Σ P(i,j)/(1+(i−j)²)    grand si voisins semblables
    energy        √(Σ P(i,j)²)           grand si peu de motifs différents
    correlation   dépendance linéaire entre niveaux voisins
  On moyenne sur 4 directions (0°, 45°, 90°, 135°) pour être insensible à la
  rotation de la cellule, et on garde deux distances (1 et 3 pixels) : détails
  fins et structures un peu plus larges.

LBP (Local Binary Patterns, Ojala 2002)
  Chaque pixel est comparé à ses 8 voisins sur un cercle de rayon 1 :
  voisin ≥ centre → 1, sinon 0. Le code binaire obtenu décrit le motif local
  (bord, coin, point, zone plate). La variante "uniform" regroupe les motifs
  en 10 classes, invariantes en rotation. On utilise l'histogramme de ces
  classes (sur l'intérieur de la cellule) et son entropie de Shannon
  H = −Σ pₖ log₂ pₖ  (texture variée ⇒ entropie élevée).
"""

from __future__ import annotations

import numpy as np
from skimage.feature import graycomatrix, graycoprops, local_binary_pattern

from ..color import rgb_to_gray01

GLCM_LEVELS = 32  # 256 niveaux regroupés en 32 : matrice 32×32
GLCM_DISTANCES = (1, 3)
GLCM_ANGLES = (0.0, np.pi / 4, np.pi / 2, 3 * np.pi / 4)
GLCM_PROPS = ("contrast", "dissimilarity", "homogeneity", "energy", "correlation")
LBP_POINTS = 8
LBP_RADIUS = 1
LBP_BINS = LBP_POINTS + 2  # nombre de classes de la variante "uniform"


def prepare_cell_gray(rgb: np.ndarray, cell_mask: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """Recadre sur la cellule et neutralise le fond. Renvoie (gris uint8, masque recadré)."""
    rows = np.flatnonzero(cell_mask.any(axis=1))
    cols = np.flatnonzero(cell_mask.any(axis=0))
    r0, r1, c0, c1 = rows[0], rows[-1] + 1, cols[0], cols[-1] + 1
    gray = (rgb_to_gray01(rgb[r0:r1, c0:c1]) * 255.0).astype(np.uint8)
    mask = cell_mask[r0:r1, c0:c1]
    filled = gray.copy()
    filled[~mask] = np.uint8(np.median(gray[mask]))
    return filled, mask


def compute_glcm_features(gray8: np.ndarray) -> dict[str, float]:
    """Descripteurs de Haralick, moyennés sur les 4 directions, pour chaque distance."""
    quantized = (gray8 // (256 // GLCM_LEVELS)).astype(np.uint8)
    glcm = graycomatrix(
        quantized,
        distances=list(GLCM_DISTANCES),
        angles=list(GLCM_ANGLES),
        levels=GLCM_LEVELS,
        symmetric=True,  # compter (i, j) et (j, i) : la direction n'a pas de sens
        normed=True,  # P devient une distribution de probabilité (somme = 1)
    )
    feats: dict[str, float] = {}
    for prop in GLCM_PROPS:
        values = graycoprops(glcm, prop)  # forme (n_distances, n_angles)
        for d_idx, dist in enumerate(GLCM_DISTANCES):
            # nan_to_num : la corrélation est indéfinie (0/0) sur une image uniforme.
            feats[f"glcm_{prop}_d{dist}"] = float(np.nan_to_num(values[d_idx].mean()))
    return feats


def compute_lbp_features(gray8: np.ndarray, mask: np.ndarray) -> dict[str, float]:
    """Histogramme LBP "uniform" sur l'intérieur de la cellule + entropie."""
    codes = local_binary_pattern(gray8, P=LBP_POINTS, R=LBP_RADIUS, method="uniform")
    hist, _ = np.histogram(codes[mask], bins=LBP_BINS, range=(0, LBP_BINS))
    prob = hist / max(hist.sum(), 1)
    feats = {f"lbp_bin_{k}": float(prob[k]) for k in range(LBP_BINS)}
    nonzero = prob[prob > 0]
    feats["lbp_entropy"] = float(-(nonzero * np.log2(nonzero)).sum())
    return feats
