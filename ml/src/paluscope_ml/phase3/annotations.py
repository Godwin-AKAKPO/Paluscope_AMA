"""Annotations d'experts (rectangles) → étiquette de chaque cellule découpée.

Format lu : un CSV, une ligne par objet, en pixels :
    Image_name, xmin, ymin, width, height, Class

Les fichiers YOLO livrés avec les frottis ougandais ne sont PAS utilisés : leurs
12 288 lignes contiennent (xmin, ymin, (xmin+l)/2, (ymin+h)/2) au lieu de
(x centre, y centre, l, h). Leurs rectangles tombent à côté des cellules.
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

import numpy as np
import pandas as pd

ROLES = ("parasite", "ignore", "artifact")
COLUMNS = ["Image_name", "xmin", "ymin", "width", "height", "Class"]


@dataclass(frozen=True)
class Box:
    role: str  # parasite | ignore | artifact
    x0: int
    y0: int
    x1: int
    y1: int


def check_classes(classes: dict | None) -> dict[str, str]:
    """Refuse de deviner : les classes doivent être renseignées après lecture des fichiers."""
    if not classes:
        raise ValueError(
            "external.classes est vide dans ml/configs/phase3.yaml : ouvrir le fichier "
            "d'annotation et la datasheet, puis indiquer le rôle de chaque classe."
        )
    unknown = set(classes.values()) - set(ROLES)
    if unknown:
        raise ValueError(f"Rôles inconnus : {sorted(unknown)}. Rôles possibles : {ROLES}")
    return dict(classes)


def read_csv(path: Path, classes: dict[str, str]) -> tuple[dict[str, list[Box]], int]:
    """Lit le CSV. Renvoie {nom de la photo: rectangles} et le nombre de doublons retirés.

    Une colonne absente, une classe inconnue ou un rectangle impossible est une ERREUR.
    """
    table = pd.read_csv(path)
    missing = [c for c in COLUMNS if c not in table.columns]
    if missing:
        raise ValueError(f"{path} : colonnes absentes {missing}")
    unique = table[COLUMNS].drop_duplicates()
    unknown = set(unique["Class"]) - set(classes)
    if unknown:
        raise ValueError(f"{path} : classes {unknown} absentes de external.classes")
    corner, size = unique[["xmin", "ymin"]], unique[["width", "height"]]
    # Écrit à l'endroit pour qu'une valeur manquante (NaN) soit refusée elle aussi.
    if not ((corner >= 0).all(axis=None) and (size > 0).all(axis=None)):
        raise ValueError(f"{path} : rectangle vide, négatif ou incomplet")
    boxes: dict[str, list[Box]] = {}
    for name, x, y, w, h, cls in unique.itertuples(index=False):
        box = Box(classes[cls], round(x), round(y), round(x + w), round(y + h))
        boxes.setdefault(name, []).append(box)
    return boxes, len(table) - len(unique)


# Part minimale commune entre un rectangle et une cellule pour les associer.
MIN_SHARE = 0.5


def assign_boxes(labels: np.ndarray, boxes: list[Box]) -> tuple[dict[int, set[str]], list[Box]]:
    """Associe chaque rectangle à la cellule qui en occupe la plus grande part.

    La cellule doit vraiment correspondre : au moins la moitié de la cellule est dans le
    rectangle, ou elle remplit au moins la moitié du rectangle. Sinon, quand la cellule
    annotée a été perdue au découpage, une voisine qui dépasse à peine dans le rectangle
    serait étiquetée « parasitée » à tort.

    Renvoie {numéro de cellule: rôles reçus} et les rectangles sans cellule.
    """
    found: dict[int, set[str]] = {}
    areas = np.bincount(labels.ravel())
    orphans = []
    for box in boxes:
        window = labels[box.y0 : box.y1, box.x0 : box.x1]
        counts = np.bincount(window.ravel()) if window.size else np.zeros(1, dtype=int)
        inside = counts / np.maximum(areas[: len(counts)], 1)
        filled = counts / max(window.size, 1)
        counts[(inside < MIN_SHARE) & (filled < MIN_SHARE)] = 0
        counts[0] = 0
        if counts.sum() == 0:
            orphans.append(box)
            continue
        found.setdefault(int(np.argmax(counts)), set()).add(box.role)
    return found, orphans
