"""Cellules SYNTHÉTIQUES pour les tests automatiques et les démonstrations.

Ces images imitent grossièrement le format NIH (globule rose sur fond noir ;
taches violettes pour une cellule "parasitée"). Elles servent uniquement à
vérifier que le code fonctionne de bout en bout, rapidement et sans données
réelles. Elles n'ont AUCUNE valeur biologique : ne jamais entraîner un modèle
destiné à l'analyse sur ces images.
"""

from __future__ import annotations

import io
from pathlib import Path

import numpy as np
from PIL import Image


def make_cell(parasitized: bool, rng: np.random.Generator, size: int = 90) -> np.ndarray:
    """Une image RGB uint8 (size×size) d'un globule synthétique."""
    yy, xx = np.mgrid[:size, :size].astype(np.float32)
    cy, cx = size / 2 + rng.uniform(-3, 3), size / 2 + rng.uniform(-3, 3)
    ry, rx = rng.uniform(0.32, 0.42) * size, rng.uniform(0.32, 0.42) * size
    dist = ((yy - cy) / ry) ** 2 + ((xx - cx) / rx) ** 2
    cell = dist <= 1.0

    base = np.array([205, 150, 165], dtype=np.float32) + rng.normal(0, 6, 3)
    img = np.zeros((size, size, 3), dtype=np.float32)
    # Liseré légèrement plus sombre près du bord, comme un vrai globule.
    shading = 1.0 - 0.12 * np.clip(dist, 0, 1) ** 4
    img[cell] = base * shading[cell, None]

    if parasitized:
        for _ in range(int(rng.integers(1, 4))):
            angle, radius = rng.uniform(0, 2 * np.pi), rng.uniform(0, 0.55)
            sy, sx = cy + radius * ry * np.sin(angle), cx + radius * rx * np.cos(angle)
            spot = (yy - sy) ** 2 + (xx - sx) ** 2 <= rng.uniform(2.0, 4.0) ** 2
            img[spot & cell] = np.array([95, 45, 125], dtype=np.float32)

    img[cell] += rng.normal(0, 3.0, size=(int(cell.sum()), 3))
    return np.clip(img, 0, 255).astype(np.uint8)


def to_png_bytes(rgb: np.ndarray) -> bytes:
    buffer = io.BytesIO()
    Image.fromarray(rgb).save(buffer, format="PNG")
    return buffer.getvalue()


def write_synthetic_nih_dataset(
    root: str | Path,
    n_infected_patients: int = 8,
    n_healthy_patients: int = 4,
    cells_per_class: int = 6,
    seed: int = 0,
) -> Path:
    """Écrit un mini-dataset au format NIH : root/Parasitized/*.png, root/Uninfected/*.png.

    Les noms suivent la convention NIH (préfixe C<n> = patient) pour que le
    découpage par patient soit testé exactement comme sur les vraies données.
    Patients infectés : cellules dans les deux dossiers. Patients sains :
    cellules dans Uninfected uniquement (comme dans la cohorte NIH).
    """
    rng = np.random.default_rng(seed)
    root = Path(root)
    for sub in ("Parasitized", "Uninfected"):
        (root / sub).mkdir(parents=True, exist_ok=True)

    for p in range(n_infected_patients + n_healthy_patients):
        infected = p < n_infected_patients
        prefix = f"C{100 + p}P{p}ThinF_IMG_20260101_120000"
        for k in range(cells_per_class):
            healthy = make_cell(False, rng)
            Image.fromarray(healthy).save(root / "Uninfected" / f"{prefix}_cell_{k}.png")
            if infected:
                Image.fromarray(make_cell(True, rng)).save(
                    root / "Parasitized" / f"{prefix}_cell_{100 + k}.png"
                )
    return root
