"""Photo de frottis MINCE entière → cellules isolées au format NIH.

Les modèles lisent UNE cellule, détourée sur fond noir. Une photo de frottis en
contient des dizaines. Ce module fait le lien :

    1. compensation de l'éclairage : écart de couleur au fond estimé localement ;
    2. seuil à mi-hauteur entre le fond et une cellule typique (point de départ : Otsu) ;
    3. séparation des cellules qui se touchent : ligne de partage des eaux
       (watershed) sur la distance au bord ;
    4. rejet de ce qui n'est pas exploitable, AVEC la raison : cellule coupée par
       le bord, débris, paquet inséparable ;
    5. recadrage : fond noir et même échelle que NIH.

Pourquoi remettre à l'échelle ? Les features de forme et de texture sont en
pixels. Une photo plus zoomée donnerait des cellules « plus grandes » alors que
rien n'a changé dans le sang.

Ne convient PAS aux gouttes épaisses : les globules rouges y sont détruits.
"""

from __future__ import annotations

from collections import Counter
from dataclasses import dataclass

import cv2
import numpy as np
from scipy import ndimage as ndi
from skimage.feature import peak_local_max
from skimage.measure import regionprops
from skimage.segmentation import watershed

WORK_SIZE = 1200  # le découpage se fait sur une copie dont le grand côté vaut 1200 px
VIGNETTE_LEVEL = 0.4  # sous 40 % de la lumière du champ ET relié au bord = noir de l'oculaire
VIGNETTE_MARGIN = 0.015  # bord flou de l'oculaire, retiré aussi (fraction du grand côté)
MIN_CELL_COVER = 0.05  # un « avant-plan » plus petit que 5 % du champ : taches, pas globules
MIN_CONTRAST = 0.03  # écart au fond minimal (3 %) pour croire à la présence de cellules
MIN_AREA_RATIO = 0.35  # plus petit que 35 % de la cellule médiane : débris
MAX_AREA_RATIO = 1.9  # plus grand que 1,9 cellule médiane : paquet non séparé
MIN_SOLIDITY = 0.85  # contour trop creusé : paquet ou cellule abîmée
CROP_MARGIN = 2  # pixels noirs gardés autour de la cellule


@dataclass(frozen=True)
class FieldSegmentation:
    """Cellules trouvées sur une photo."""

    labels: np.ndarray  # int (H, W), taille d'origine : 0 = fond, k = cellule k
    kept: tuple[int, ...]  # numéros des cellules exploitables
    rejected: dict[int, str]  # numéro → raison du rejet
    median_diameter: float  # diamètre médian des cellules gardées (pixels d'origine)

    @property
    def rejection_counts(self) -> dict[str, int]:
        return dict(Counter(self.rejected.values()))


def _vignette(gray: np.ndarray) -> np.ndarray:
    """Zone noire reliée au bord (photo prise à travers un oculaire), bord flou compris."""
    dark = gray < VIGNETTE_LEVEL * np.percentile(gray, 90)
    labels, _ = ndi.label(dark)
    border = np.unique(np.concatenate([labels[0], labels[-1], labels[:, 0], labels[:, -1]]))
    mask = np.isin(labels, border[border > 0])
    # Une cellule sombre qui touche le bord n'est pas une vignette.
    if mask.mean() <= 0.005:
        return np.zeros_like(mask)
    margin = max(1, round(VIGNETTE_MARGIN * max(gray.shape)))
    return ndi.distance_transform_edt(~mask) <= margin


def _background(rgb01: np.ndarray, outside: np.ndarray, tiles: int = 8) -> np.ndarray:
    """Couleur du fond, estimée localement : pixels les plus clairs de grandes tuiles."""
    h, w = outside.shape
    light = rgb01.mean(axis=2)
    bright = light >= np.percentile(light[~outside], 85)
    overall = np.median(rgb01[bright & ~outside], axis=0)
    grid = np.empty((tiles, tiles, 3), dtype=np.float32)
    for i in range(tiles):
        for j in range(tiles):
            tile = np.s_[
                i * h // tiles : (i + 1) * h // tiles, j * w // tiles : (j + 1) * w // tiles
            ]
            inside = ~outside[tile]
            if inside.mean() < 0.2:
                grid[i, j] = overall
                continue
            pixels, level = rgb01[tile][inside], light[tile][inside]
            grid[i, j] = np.median(pixels[level >= np.percentile(level, 80)], axis=0)
    # Une tuile entièrement couverte de cellules donnerait un faux fond : on la corrige
    # par ses voisines, et on interdit un fond bien plus sombre que le reste.
    grid = np.stack([ndi.median_filter(grid[..., c], 3) for c in range(3)], axis=-1)
    grid = np.maximum(grid, 0.6 * overall)
    return cv2.resize(grid, (w, h), interpolation=cv2.INTER_CUBIC)


def _otsu(values: np.ndarray) -> float:
    return cv2.threshold(values.reshape(-1, 1), 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)[0]


def _foreground(rgb: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """Masque des cellules et masque de la zone hors champ, sur l'image de travail."""
    rgb01 = cv2.GaussianBlur(rgb, (0, 0), 1.2).astype(np.float32) / 255.0
    outside = _vignette(rgb01[..., 1])
    if outside.all():
        return np.zeros_like(outside), outside
    # Écart au fond sur les TROIS canaux : une cellule pâle ou bleutée peut avoir
    # presque le même vert que le fond tout en ayant une autre teinte.
    ratio = rgb01 / np.maximum(_background(rgb01, outside), 1e-3)
    contrast = np.sqrt(((1.0 - ratio) ** 2).mean(axis=2))
    contrast8 = np.clip(contrast * 255 * 2, 0, 255).astype(np.uint8)
    values = contrast8[~outside]
    otsu = _otsu(values)
    # Taches de colorant et poussières, très contrastées, peuvent attirer le seuil au-dessus
    # des globules pâles. On les met de côté et on cherche à nouveau les globules.
    while (values > otsu).mean() < MIN_CELL_COVER:
        rest = values[values <= otsu]
        lower = _otsu(rest)
        if lower >= otsu or np.median(rest[rest > lower]) < MIN_CONTRAST * 255 * 2:
            break
        values, otsu = rest, lower
    cells = values[values > otsu]
    if len(cells) == 0 or np.median(cells) < MIN_CONTRAST * 255 * 2:
        return np.zeros_like(outside), outside
    # Otsu est tiré vers le haut par les noyaux et parasites très foncés, et perd les
    # globules pâles. On coupe à mi-hauteur entre le fond et une cellule typique.
    level = float(np.median(values[values <= otsu]))
    threshold = min(otsu, level + 0.5 * (float(np.median(cells)) - level))
    mask = (contrast8 > threshold) & ~outside
    kernel = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (5, 5))
    mask = cv2.morphologyEx(mask.astype(np.uint8), cv2.MORPH_OPEN, kernel).astype(bool)
    return mask, outside


def _typical(values: np.ndarray, weights: np.ndarray) -> float:
    """Médiane pondérée par la surface : cent débris ne pèsent pas plus qu'une cellule."""
    order = np.argsort(values)
    cumulated = np.cumsum(np.asarray(weights, dtype=np.float64)[order])
    return float(np.asarray(values)[order][np.searchsorted(cumulated, cumulated[-1] / 2)])


def _fill_small_holes(mask: np.ndarray, max_area: float) -> np.ndarray:
    """Remplit le centre clair des globules, mais pas le fond enfermé entre plusieurs cellules."""
    holes, n = ndi.label(ndi.binary_fill_holes(mask) & ~mask)
    if n == 0:
        return mask
    areas = np.bincount(holes.ravel())
    small = np.flatnonzero(areas <= max_area)
    return mask | np.isin(holes, small[small > 0])


def segment_field(rgb: np.ndarray) -> FieldSegmentation:
    """Repère chaque globule d'une photo de frottis mince (RGB uint8)."""
    h, w = rgb.shape[:2]
    shrink = min(1.0, WORK_SIZE / max(h, w))
    small = (
        cv2.resize(rgb, None, fx=shrink, fy=shrink, interpolation=cv2.INTER_AREA)
        if shrink < 1
        else rgb
    )
    mask, outside = _foreground(small)

    # Rayon typique : pic de la distance au bord dans chaque composante.
    filled = ndi.binary_fill_holes(mask)
    distance = ndi.distance_transform_edt(filled)
    components, n = ndi.label(filled)
    empty = FieldSegmentation(np.zeros((h, w), dtype=np.int32), (), {}, float("nan"))
    if n == 0:
        return empty
    peaks = ndi.maximum(distance, components, np.arange(1, n + 1))
    if peaks.max() <= 3:
        return empty
    radius = _typical(peaks, np.bincount(components.ravel())[1:])

    mask = _fill_small_holes(mask, max_area=0.5 * np.pi * radius**2)
    distance = ndi.gaussian_filter(ndi.distance_transform_edt(mask), 0.1 * radius)
    components, _ = ndi.label(mask)
    seeds = peak_local_max(
        distance,
        min_distance=max(2, int(0.75 * radius)),
        threshold_abs=0.4 * radius,
        labels=components,
        exclude_border=False,
    )
    markers = np.zeros(mask.shape, dtype=np.int32)
    markers[tuple(seeds.T)] = np.arange(1, len(seeds) + 1)
    labels = watershed(-distance, markers, mask=mask)

    # --- Tri : une cellule coupée par la vignette compte comme coupée par le bord.
    near_outside = ndi.binary_dilation(outside, iterations=2)
    regions = regionprops(labels)
    rows, cols = labels.shape
    cut = {
        r.label
        for r in regions
        if r.bbox[0] <= 1 or r.bbox[1] <= 1 or r.bbox[2] >= rows - 1 or r.bbox[3] >= cols - 1
    } | set(np.unique(labels[near_outside]).tolist())
    whole = np.array([r.area for r in regions if r.label not in cut])
    if len(whole) == 0:
        return empty
    median_area = _typical(whole, whole)
    kept, rejected = [], {}
    for r in regions:
        if r.label in cut:
            rejected[r.label] = "coupée par le bord"
        elif r.area < MIN_AREA_RATIO * median_area:
            rejected[r.label] = "débris"
        elif r.area > MAX_AREA_RATIO * median_area or r.solidity < MIN_SOLIDITY:
            rejected[r.label] = "paquet inséparable"
        else:
            kept.append(r.label)
    diameters = [r.equivalent_diameter_area for r in regions if r.label in set(kept)]
    full = cv2.resize(labels.astype(np.float32), (w, h), interpolation=cv2.INTER_NEAREST)
    return FieldSegmentation(
        labels=full.astype(np.int32),
        kept=tuple(kept),
        rejected=rejected,
        median_diameter=float(np.median(diameters)) / shrink if diameters else float("nan"),
    )


def crop_cell(
    rgb: np.ndarray,
    labels: np.ndarray,
    label: int,
    scale: float = 1.0,
    rim: float = 0.0,
    box: tuple[slice, slice] | None = None,
) -> np.ndarray:
    """Une cellule détourée sur fond noir, remise à l'échelle.

    `scale` : diamètre visé / diamètre observé.
    `rim`   : élargit le masque de cette fraction du diamètre. Les cellules NIH
              gardent un mince liseré de fond autour du globule ; sans lui, les
              features de contour et de contraste différeraient à cause de nous.
    `box`   : cadre de la cellule s'il est déjà connu (évite de parcourir la photo).
    """
    if box is None:
        box = ndi.find_objects((labels == label).astype(np.uint8))[0]
    rows, cols = box
    diameter = 2.0 * np.sqrt((labels[box] == label).sum() / np.pi)
    grow = int(round(rim * diameter))
    pad = grow + 1
    top, bottom = max(rows.start - pad, 0), min(rows.stop + pad, labels.shape[0])
    left, right = max(cols.start - pad, 0), min(cols.stop + pad, labels.shape[1])
    window = labels[top:bottom, left:right]
    mask = (window == label).astype(np.uint8)
    if grow:
        disk = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * grow + 1, 2 * grow + 1))
        # Le liseré ne doit pas mordre sur la cellule voisine.
        mask = cv2.dilate(mask, disk) * ((window == 0) | (window == label)).astype(np.uint8)
    crop = rgb[top:bottom, left:right]
    if scale != 1.0:
        size = (max(8, round(crop.shape[1] * scale)), max(8, round(crop.shape[0] * scale)))
        method = cv2.INTER_AREA if scale < 1 else cv2.INTER_CUBIC
        crop = cv2.resize(crop, size, interpolation=method)
        mask = cv2.resize(mask, size, interpolation=cv2.INTER_NEAREST)
    # Le noir est réservé au fond : on relève les pixels de cellule presque noirs.
    out = np.where(mask[..., None] > 0, np.maximum(crop, 12), 0).astype(np.uint8)
    return cv2.copyMakeBorder(
        out, CROP_MARGIN, CROP_MARGIN, CROP_MARGIN, CROP_MARGIN, cv2.BORDER_CONSTANT, value=0
    )
