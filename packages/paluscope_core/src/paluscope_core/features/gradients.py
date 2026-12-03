"""Features de gradients : les CONTOURS internes de la cellule (`grad_`, `hog_`).

Gradient de Sobel
  Le gradient ∇I = (∂I/∂x, ∂I/∂y) indique dans quelle direction l'intensité
  change le plus vite ; sa norme |∇I| = √(Gx² + Gy²) mesure la "force" du bord.
  Sobel approxime ces dérivées par une convolution 3×3 qui lisse légèrement
  (moins sensible au bruit qu'une simple différence entre pixels voisins).
  Un parasite crée des bords internes nets ⇒ gradients plus forts à l'intérieur.

HOG (Histogram of Oriented Gradients, Dalal & Triggs 2005)
  On découpe l'image en cellules de 16×16 pixels et on construit dans chacune
  un histogramme des ORIENTATIONS de gradient, pondéré par leur norme.
  L'image est d'abord redimensionnée à 64×64 pour que toutes les cellules
  sanguines produisent le même nombre de blocs, quelle que soit leur taille.
  On résume ensuite le descripteur par orientation (moyenne sur tous les blocs)
  ⇒ 8 valeurs : "quelle part des contours est orientée dans chaque direction".
"""

from __future__ import annotations

import cv2
import numpy as np
from skimage.feature import hog

HOG_SIZE = 64
HOG_ORIENTATIONS = 8
HOG_PIXELS_PER_CELL = (16, 16)
HOG_CELLS_PER_BLOCK = (2, 2)


def compute_gradient_features(gray8: np.ndarray, mask: np.ndarray) -> dict[str, float]:
    """Statistiques de la norme du gradient de Sobel à l'intérieur de la cellule."""
    gray = gray8.astype(np.float32) / 255.0
    gx = cv2.Sobel(gray, cv2.CV_32F, 1, 0, ksize=3)
    gy = cv2.Sobel(gray, cv2.CV_32F, 0, 1, ksize=3)
    magnitude = np.sqrt(gx**2 + gy**2)

    # Intérieur : on retire 2 px le long du contour (le bord du globule n'est pas
    # un détail interne).
    interior = cv2.erode(mask.astype(np.uint8), np.ones((5, 5), np.uint8)).astype(bool)
    if interior.sum() < 10:
        interior = mask
    values = magnitude[interior]
    return {
        "grad_mag_mean": float(values.mean()),
        "grad_mag_std": float(values.std()),
        "grad_mag_p95": float(np.percentile(values, 95)),
    }


def compute_hog_features(gray8: np.ndarray) -> dict[str, float]:
    """Distribution globale des orientations de contours (8 directions)."""
    resized = cv2.resize(gray8, (HOG_SIZE, HOG_SIZE), interpolation=cv2.INTER_AREA)
    descriptor = hog(
        resized,
        orientations=HOG_ORIENTATIONS,
        pixels_per_cell=HOG_PIXELS_PER_CELL,
        cells_per_block=HOG_CELLS_PER_BLOCK,
        block_norm="L2-Hys",  # normalisation par bloc : robuste aux variations d'éclairage
        feature_vector=True,
    )
    # Le vecteur est une suite de blocs de 8 orientations : on le replie en
    # (n_valeurs / 8, 8) puis on moyenne colonne par colonne.
    per_orientation = descriptor.reshape(-1, HOG_ORIENTATIONS).mean(axis=0)
    feats = {f"hog_orient_{k}": float(v) for k, v in enumerate(per_orientation)}
    feats["hog_std"] = float(descriptor.std())
    return feats
