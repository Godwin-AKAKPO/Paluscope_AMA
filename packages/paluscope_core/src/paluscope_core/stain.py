"""Normalisation des couleurs par transfert de Reinhard, version robuste, en L*a*b*.

    canal' = (canal − centre_photo) · (dispersion_référence / dispersion_photo) + centre_référence

Trois précautions :
  - les statistiques sont prises sur les CELLULES, pas sur le fond : les images
    NIH n'ont plus de fond, on comparerait sinon des choses différentes ;
  - la correction s'applique à la photo ENTIÈRE. Corriger chaque cellule à part
    effacerait ce qui distingue une cellule parasitée de ses voisines ;
  - centre = médiane, dispersion = 1,4826 × MAD mesurée À L'INTÉRIEUR de chaque
    cellule (puis médiane sur les cellules). L'écart-type de toute la photo contient
    aussi l'éclairage inégal, les différences entre cellules et les parasites ;
    s'en servir réduirait le contraste, donc effacerait les parasites.
"""

from __future__ import annotations

from dataclasses import asdict, dataclass

import cv2
import numpy as np

from .color import rgb_to_lab

# Une correction de contraste plus forte que ×2 (ou ÷2) amplifierait surtout le bruit.
MAX_GAIN = 2.0


@dataclass(frozen=True)
class StainStats:
    """Centre et dispersion robustes de L*, a*, b* sur des pixels de cellules."""

    center: tuple[float, float, float]
    spread: tuple[float, float, float]

    def to_dict(self) -> dict:
        return asdict(self)


def stain_stats(rgb: np.ndarray, labels: np.ndarray) -> StainStats:
    """Statistiques des cellules numérotées 1, 2, 3… dans `labels` (0 = ignoré)."""
    inside = labels > 0
    if not inside.any():
        raise ValueError("Aucun pixel de cellule : statistiques de couleur impossibles.")
    pixels, cells = rgb_to_lab(rgb)[inside], labels[inside]
    order = np.argsort(cells, kind="stable")
    starts = np.flatnonzero(np.diff(cells[order])) + 1
    spreads = [
        np.median(np.abs(cell - np.median(cell, axis=0)), axis=0)
        for cell in np.split(pixels[order], starts)
    ]
    center, spread = np.median(pixels, axis=0), 1.4826 * np.median(spreads, axis=0)
    return StainStats(tuple(float(v) for v in center), tuple(float(v) for v in spread))


def reinhard(rgb: np.ndarray, source: StainStats, target: StainStats) -> np.ndarray:
    """Amène les couleurs de la photo (décrites par `source`) vers `target`."""
    gain = np.array(target.spread) / np.maximum(np.array(source.spread), 1e-6)
    gain = np.clip(gain, 1 / MAX_GAIN, MAX_GAIN).astype(np.float32)
    shifted = (rgb_to_lab(rgb) - np.array(source.center, dtype=np.float32)) * gain
    lab = shifted + np.array(target.center, dtype=np.float32)
    lab[..., 0] = np.clip(lab[..., 0], 0, 100)
    out = cv2.cvtColor(lab.astype(np.float32), cv2.COLOR_LAB2RGB)
    return (np.clip(out, 0, 1) * 255).round().astype(np.uint8)
