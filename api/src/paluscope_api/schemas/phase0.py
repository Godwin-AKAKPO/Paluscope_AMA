"""Schémas de la route /phase0/analyze (démo de la Phase 0)."""

from __future__ import annotations

from typing import Any

from pydantic import Field

from .base import Schema


class Phase0Images(Schema):
    """Les images de chaque étape, en PNG encodé en data URL (prêtes pour <img src>)."""

    rgb: str = Field(description="1. Image RGB lue (PIL, convertie en RGB).")
    gray: str = Field(description="2. Niveaux de gris (`to_gray`), affichés de 0 (noir) à 1 (blanc).")
    manual: str = Field(description="3. Seuillage manuel : pixel > seuil → blanc.")
    otsu: str = Field(description="4. Seuillage d'Otsu : seuil choisi automatiquement.")
    hue: str = Field(description="6. Canal H (teinte) de l'espace HSV.")
    saturation: str = Field(description="6. Canal S (saturation) de l'espace HSV.")
    value: str = Field(description="6. Canal V (luminosité) de l'espace HSV.")
    cell: str = Field(description="7. Cellule : pixels dont la luminosité V dépasse le fond noir.")
    color: str = Field(description="8. Pixels magenta plus saturés que le cytoplasme.")
    mask: str = Field(description="9. Masque nettoyé (trous comblés, taches trop petites/grandes écartées).")
    overlay: str = Field(description="10. Zones candidates : cadre rouge autour de chaque tache.")


class Phase0Histogram(Schema):
    """Histogramme des niveaux de gris : 64 classes sur [0, 1] (comme `ax.hist(..., bins=64)`)."""

    counts: list[int] = Field(description="Nombre de pixels dans chacune des 64 classes.")
    edges: list[float] = Field(description="Les 65 bornes des classes, de 0 à 1.")


class Phase0Response(Schema):
    """Résultat complet de la lecture d'une image par le code de la Phase 0."""

    source: str = Field(description="Nom du fichier analysé.")
    shape: list[int] = Field(description="Forme du tableau RGB : [hauteur, largeur, 3].")
    dtype: str = Field(description="Type des pixels du tableau RGB (uint8).")
    threshold_manual: float = Field(description="Seuil manuel utilisé (entre 0 et 1).")
    threshold_otsu: float = Field(description="Seuil trouvé par la méthode d'Otsu.")
    images: Phase0Images = Field(description="Les images des étapes 1 à 10.")
    histogram: Phase0Histogram = Field(description="5. Histogramme des niveaux de gris.")
    report: dict[str, Any] = Field(
        description="Rapport de la Phase 0 (`build_report`), tel qu'exporté en JSON : "
        "horodatage, source, avertissement, qualité, candidats et phrases d'interprétation."
    )
