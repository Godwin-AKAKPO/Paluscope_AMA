"""Features géométriques : la FORME de la cellule (famille `geom_`).

Calculées sur le masque binaire de la cellule avec `skimage.measure.regionprops`.
Intuition biologique : un globule rouge sain est un disque assez régulier ; un
globule parasité peut être déformé, agrandi (P. vivax) ou crénelé.

Attention : l'aire et le périmètre sont en PIXELS. Ils dépendent donc du
grossissement du microscope et de la résolution de la caméra : ce sont des
features sensibles à un changement de microscope ou de caméra.
"""

from __future__ import annotations

import numpy as np
from skimage.measure import regionprops


def compute_geometric_features(cell_mask: np.ndarray) -> dict[str, float]:
    """Descripteurs de forme du masque `cell_mask` (bool H×W, une seule région)."""
    props = regionprops(cell_mask.astype(np.uint8))
    if not props:  # masque vide : ne devrait pas arriver après segment_cell
        return dict.fromkeys(GEOMETRIC_FEATURES, 0.0)
    region = props[0]

    area = float(region.area)
    perimeter = float(region.perimeter)
    major = float(region.axis_major_length)
    minor = float(region.axis_minor_length)

    # Circularité = 4πA / P². Vaut 1 pour un disque parfait, diminue quand le
    # contour devient irrégulier. Bornée à 1 car la discrétisation en pixels
    # peut sous-estimer le périmètre et donner une valeur légèrement > 1.
    circularity = min(1.0, 4.0 * np.pi * area / perimeter**2) if perimeter > 0 else 0.0

    return {
        "geom_area": area,
        "geom_perimeter": perimeter,
        # Diamètre du disque de même aire : 2·√(A/π)
        "geom_equivalent_diameter": float(region.equivalent_diameter_area),
        "geom_circularity": float(circularity),
        # Excentricité de l'ellipse de mêmes moments : 0 = cercle, → 1 = allongée
        "geom_eccentricity": float(region.eccentricity),
        # Solidité = aire / aire de l'enveloppe convexe : < 1 si le contour a des creux
        "geom_solidity": float(region.solidity),
        # Étendue = aire / aire de la boîte englobante
        "geom_extent": float(region.extent),
        # Rapport petit axe / grand axe de l'ellipse : 1 = rond, → 0 = allongé
        "geom_axis_ratio": float(minor / major) if major > 0 else 0.0,
    }


GEOMETRIC_FEATURES: tuple[str, ...] = (
    "geom_area",
    "geom_perimeter",
    "geom_equivalent_diameter",
    "geom_circularity",
    "geom_eccentricity",
    "geom_solidity",
    "geom_extent",
    "geom_axis_ratio",
)
