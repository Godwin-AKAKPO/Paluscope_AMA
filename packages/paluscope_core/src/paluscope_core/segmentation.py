"""Segmentation : isoler la cellule, puis repérer la chromatine à l'intérieur.

Étape 1 — Masque de la cellule
------------------------------
Les images du dataset NIH sont des globules rouges déjà détourés, posés sur un
fond NOIR exact (0, 0, 0) qui occupe 25 à 35 % de l'image. Si l'on calcule des
statistiques sur toute l'image, ce fond fausse tout (la "sous-exposition" et le
contraste reflètent la taille du fond, pas la cellule). On construit donc un
masque binaire :  True = pixel de la cellule, False = fond.

Deux stratégies, choisies automatiquement d'après le BORD de l'image :
  - "black_background" : le bord est noir (cas NIH) → cellule = pixels non noirs ;
  - "otsu"             : le bord est clair (photo de frottis recadrée) → la cellule,
                         plus sombre que le fond, est séparée par le seuil d'Otsu.
Si le masque obtenu est absurde (cellule < 5 % de l'image), on se replie sur
l'image entière et on le signale (`fallback = True`).

Étape 2 — Masque de la chromatine
---------------------------------
Le colorant de Giemsa teinte en violet foncé l'ADN (chromatine) du parasite.
Dans une cellule parasitée, on voit donc de petites taches nettement plus
sombres que le reste du globule. On les détecte de façon ROBUSTE et ADAPTÉE À
CHAQUE CELLULE (la coloration varie d'une lame à l'autre) :

    m  = médiane de la clarté L* dans la cellule
    σ̂  = 1.4826 × MAD   (MAD = médiane des |L* − m|)
    pixel "chromatine"  ⟺  L* < m − max(k·σ̂, Δmin)

  - La médiane et la MAD résistent aux valeurs extrêmes, contrairement à la
    moyenne et à l'écart-type : les taches elles-mêmes ne déplacent pas le seuil.
  - 1.4826 rend la MAD comparable à un écart-type si les données sont gaussiennes.
  - Δmin (en unités L*) empêche de détecter du "bruit" dans une cellule très
    uniforme où σ̂ serait quasi nul.
On érode d'abord légèrement le masque cellulaire : le liseré du globule est
naturellement sombre et serait sinon pris pour de la chromatine.
"""

from __future__ import annotations

from dataclasses import dataclass

import cv2
import numpy as np
from scipy import ndimage as ndi

from .color import rgb_to_gray01, rgb_to_lab

# --- Paramètres (documentés ici pour être modifiés en connaissance de cause) ---
BLACK_LEVEL = 0.04  # gris < 0.04 (≈ 10/255) ⇒ pixel considéré noir
BORDER_BLACK_RATIO = 0.5  # bord "noir" si plus de 50 % de ses pixels sont noirs
MIN_CELL_FRACTION = 0.05  # masque < 5 % de l'image ⇒ segmentation jugée ratée
EROSION_FRACTION = 0.04  # érosion = 4 % du diamètre équivalent de la cellule
CHROMATIN_K = 3.0  # nombre d'écarts-types robustes sous la médiane
CHROMATIN_MIN_DELTA_L = 8.0  # écart minimal de clarté (unités L*, sur 100)
MIN_BLOB_PIXELS = 3  # taches plus petites = bruit, ignorées


@dataclass(frozen=True)
class CellSegmentation:
    """Résultat de l'isolement de la cellule."""

    mask: np.ndarray  # bool (H, W) : True = cellule
    method: str  # "black_background" | "otsu" | "full_image"
    fallback: bool  # True si on a dû se replier sur l'image entière
    area_fraction: float  # part de l'image occupée par la cellule, dans [0, 1]


@dataclass(frozen=True)
class ChromatinDetection:
    """Résultat de la recherche de taches de chromatine dans la cellule."""

    mask: np.ndarray  # bool (H, W) : pixels de chromatine retenus
    labels: np.ndarray  # int (H, W) : 0 = rien, k = numéro de la tache k
    n_blobs: int  # nombre de taches retenues
    blob_areas: np.ndarray  # aire (pixels) de chaque tache, ordre des labels
    interior_mask: np.ndarray  # masque cellulaire érodé dans lequel on a cherché
    l_median: float  # médiane de L* dans l'intérieur de la cellule
    l_robust_sigma: float  # 1.4826 × MAD de L*
    l_threshold: float  # seuil de clarté effectivement appliqué


def _largest_component(mask: np.ndarray) -> np.ndarray:
    """Ne garde que la plus grande composante connexe (8-connexité) d'un masque."""
    labels, n = ndi.label(mask, structure=np.ones((3, 3), dtype=bool))
    if n <= 1:
        return mask
    sizes = np.bincount(labels.ravel())
    sizes[0] = 0  # le label 0 est le fond, on l'ignore
    return labels == int(np.argmax(sizes))


def _border_pixels(gray: np.ndarray) -> np.ndarray:
    """Concatène les pixels des 4 bords de l'image."""
    return np.concatenate([gray[0, :], gray[-1, :], gray[:, 0], gray[:, -1]])


def segment_cell(rgb: np.ndarray) -> CellSegmentation:
    """Construit le masque binaire de la cellule (voir la docstring du module)."""
    gray = rgb_to_gray01(rgb)
    h, w = gray.shape
    border_is_black = (_border_pixels(gray) < BLACK_LEVEL).mean() > BORDER_BLACK_RATIO

    if border_is_black:
        method = "black_background"
        mask = gray >= BLACK_LEVEL
    else:
        method = "otsu"
        # Otsu choisit le seuil qui sépare au mieux l'histogramme en deux classes
        # (il maximise la variance inter-classes). La cellule est la classe sombre.
        gray8 = (gray * 255).astype(np.uint8)
        _, otsu = cv2.threshold(gray8, 0, 255, cv2.THRESH_BINARY_INV + cv2.THRESH_OTSU)
        mask = otsu.astype(bool)

    # Nettoyage morphologique :
    #  - ouverture (érosion puis dilatation) : supprime les petits points isolés ;
    #  - remplissage des trous : l'intérieur clair d'un globule reste dans le masque ;
    #  - plus grande composante : on ne garde qu'UNE cellule.
    kernel = np.ones((3, 3), dtype=np.uint8)
    mask = cv2.morphologyEx(mask.astype(np.uint8), cv2.MORPH_OPEN, kernel).astype(bool)
    mask = ndi.binary_fill_holes(mask)
    mask = _largest_component(mask)

    fraction = float(mask.mean())
    if fraction < MIN_CELL_FRACTION:
        full = np.ones((h, w), dtype=bool)
        return CellSegmentation(mask=full, method="full_image", fallback=True, area_fraction=1.0)
    return CellSegmentation(mask=mask, method=method, fallback=False, area_fraction=fraction)


def detect_chromatin(rgb: np.ndarray, cell_mask: np.ndarray) -> ChromatinDetection:
    """Repère les taches sombres (chromatine colorée au Giemsa) dans la cellule."""
    lab = rgb_to_lab(rgb)
    lightness = lab[..., 0]

    # 1. Intérieur de la cellule : érosion proportionnelle à la taille de la cellule.
    #    Diamètre équivalent = diamètre du disque de même aire = 2·√(aire/π).
    area = float(cell_mask.sum())
    eq_diameter = 2.0 * np.sqrt(area / np.pi)
    radius = max(1, int(round(EROSION_FRACTION * eq_diameter)))
    disk = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * radius + 1, 2 * radius + 1))
    interior = cv2.erode(cell_mask.astype(np.uint8), disk).astype(bool)
    if interior.sum() < 10:  # cellule minuscule : on garde le masque non érodé
        interior = cell_mask

    # 2. Statistiques robustes de la clarté dans l'intérieur.
    values = lightness[interior]
    l_median = float(np.median(values))
    mad = float(np.median(np.abs(values - l_median)))
    sigma = 1.4826 * mad
    threshold = l_median - max(CHROMATIN_K * sigma, CHROMATIN_MIN_DELTA_L)

    # 3. Pixels nettement plus sombres que le reste du globule.
    candidate = interior & (lightness < threshold)

    # 4. Regroupement en taches (composantes connexes) et rejet des trop petites.
    labels, n = ndi.label(candidate, structure=np.ones((3, 3), dtype=bool))
    if n > 0:
        areas = np.bincount(labels.ravel())[1:]  # aire de chaque label 1..n
        keep = np.flatnonzero(areas >= MIN_BLOB_PIXELS) + 1
        kept_mask = np.isin(labels, keep)
        # Renumérotation 1..k des taches conservées.
        labels, n = ndi.label(kept_mask, structure=np.ones((3, 3), dtype=bool))
        blob_areas = np.bincount(labels.ravel())[1:] if n > 0 else np.zeros(0, dtype=int)
    else:
        kept_mask = candidate
        blob_areas = np.zeros(0, dtype=int)

    return ChromatinDetection(
        mask=kept_mask,
        labels=labels,
        n_blobs=int(n),
        blob_areas=blob_areas,
        interior_mask=interior,
        l_median=l_median,
        l_robust_sigma=sigma,
        l_threshold=float(threshold),
    )
