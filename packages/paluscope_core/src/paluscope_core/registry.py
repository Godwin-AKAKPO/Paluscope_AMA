"""Registre des datasets et lecture des identifiants contenus dans les noms de fichiers.

Le cahier des charges exige de documenter, pour chaque image : provenance,
licence, appareil, type de frottis, et d'éviter de placer un même patient dans
plusieurs partitions (train / validation / test).

Identifiant patient du dataset NIH
----------------------------------
Les fichiers NIH sont nommés ainsi :

    C100P61ThinF_IMG_20150918_144104_cell_162.png
    └──┘└──────────────────────────────┘     └─┘
    patient      champ microscopique         n° de la cellule dans le champ

Le préfixe `C<nombre>` identifie le PATIENT. Vérification faite sur les
27 558 fichiers : 200 préfixes distincts, dont 150 présents dans les deux
classes et 50 uniquement dans "Uninfected". Cela correspond exactement à la
cohorte publiée (150 patients infectés par P. falciparum, 50 patients sains).

Règle déontologique : si un nom ne suit pas ce format, on renvoie None. On
n'invente JAMAIS d'identifiant patient.
"""

from __future__ import annotations

import re
from dataclasses import dataclass

# ^C(\d+)  : "C" suivi de chiffres, en début de nom → identifiant patient.
_PATIENT_RE = re.compile(r"^C(?P<num>\d+)")
# _cell_(\d+) : numéro de la cellule dans le champ, juste avant l'extension.
_CELL_RE = re.compile(r"_cell_(?P<idx>\d+)$")


@dataclass(frozen=True)
class NihFileInfo:
    """Informations extraites d'un nom de fichier NIH (None si absentes)."""

    patient_id: str | None  # ex. "C100"
    field_id: str | None  # ex. "C100P61ThinF_IMG_20150918_144104" (photo d'origine)
    cell_index: int | None  # ex. 162


def parse_nih_filename(stem: str) -> NihFileInfo:
    """Analyse le nom (sans extension) d'un fichier du dataset NIH."""
    patient = _PATIENT_RE.match(stem)
    cell = _CELL_RE.search(stem)
    return NihFileInfo(
        patient_id=f"C{patient.group('num')}" if patient else None,
        field_id=stem[: cell.start()] if cell else None,
        cell_index=int(cell.group("idx")) if cell else None,
    )


# -----------------------------------------------------------------------------
# Catalogue des datasets utilisés en Phase 2 (sources : cahier des charges, section 15)
# -----------------------------------------------------------------------------
DATASET_CATALOG: dict[str, dict] = {
    "nih_malaria": {
        "name": "NIH/NLM Malaria Cell Images",
        "status": "ingéré",
        "role": "Entraînement, validation et test des modèles de la Phase 2.",
        "smear_type": "thin",
        "unit": "cellule isolée (globule rouge détouré sur fond noir)",
        "labels": {"Parasitized": 1, "Uninfected": 0},
        "species": "Plasmodium falciparum",
        "acquisition": (
            "Frottis minces colorés au Giemsa, photographiés avec la caméra d'un smartphone "
            "monté sur un microscope optique (Chittagong Medical College Hospital, Bangladesh) ; "
            "annotation par un lecteur expert (MORU, Bangkok)."
        ),
        "cohort": "200 patients : 150 infectés, 50 sains.",
        "expected_images": 27558,
        "license": (
            "Mis à disposition publiquement par la U.S. National Library of Medicine. "
            "Vérifier les conditions d'utilisation sur la page officielle avant toute diffusion."
        ),
        "references": [
            "https://lhncbc.nlm.nih.gov/LHC-research/LHC-projects/image-processing/malaria-datasheet.html",
            "https://pmc.ncbi.nlm.nih.gov/articles/PMC7277980/",
        ],
        "patient_id_source": "Préfixe C<n> du nom de fichier (voir paluscope_core.registry).",
    },
}
