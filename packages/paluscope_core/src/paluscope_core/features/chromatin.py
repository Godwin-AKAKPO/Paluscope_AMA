"""Features de chromatine : la signature directe du parasite (famille `chrom_`).

C'est la famille la plus "biologique" : elle décrit les taches sombres
repérées par `segmentation.detect_chromatin` (voir sa documentation pour la
définition du seuil robuste médiane − k·σ̂).

  chrom_n_blobs            nombre de taches sombres dans la cellule
  chrom_area_ratio         surface totale des taches / surface de la cellule
  chrom_largest_ratio      surface de la plus grande tache / surface de la cellule
  chrom_darkest_z          (médiane L* − percentile 1 de L*) / σ̂ :
                           "de combien d'écarts-types robustes le point le plus
                           sombre s'écarte du globule". Continue, définie même
                           sans tache : c'est souvent la feature la plus utile.
  chrom_l_contrast         médiane L* − L* moyen des taches  (0 si aucune tache)
  chrom_a_shift            a* moyen des taches − médiane a*  (rouge ↔ vert)
  chrom_b_shift            b* moyen des taches − médiane b*  (jaune ↔ bleu ;
                           la chromatine violette tire vers le bleu ⇒ négatif)
  chrom_sat_shift          saturation moyenne des taches − saturation médiane
  chrom_l_robust_sigma     σ̂ = 1.4826·MAD de L* : hétérogénéité de la cellule
"""

from __future__ import annotations

import numpy as np

from ..color import rgb_to_hsv01, rgb_to_lab
from ..segmentation import ChromatinDetection

# σ̂ plancher (unités L*) : évite de diviser par ~0 dans chrom_darkest_z.
SIGMA_FLOOR = 1.0


def compute_chromatin_features(
    rgb: np.ndarray, cell_mask: np.ndarray, chromatin: ChromatinDetection
) -> dict[str, float]:
    """Résume la détection de chromatine en 9 nombres."""
    lab = rgb_to_lab(rgb)
    sat = rgb_to_hsv01(rgb)[..., 1]
    interior = chromatin.interior_mask
    spots = chromatin.mask
    cell_area = max(float(cell_mask.sum()), 1.0)

    l_interior = lab[..., 0][interior]
    sigma = max(chromatin.l_robust_sigma, SIGMA_FLOOR)
    darkest_z = (chromatin.l_median - float(np.percentile(l_interior, 1))) / sigma

    feats = {
        "chrom_n_blobs": float(chromatin.n_blobs),
        "chrom_area_ratio": float(spots.sum()) / cell_area,
        "chrom_largest_ratio": (
            float(chromatin.blob_areas.max()) / cell_area if chromatin.n_blobs else 0.0
        ),
        "chrom_darkest_z": float(darkest_z),
        "chrom_l_robust_sigma": float(chromatin.l_robust_sigma),
    }

    if chromatin.n_blobs:
        a_med = float(np.median(lab[..., 1][interior]))
        b_med = float(np.median(lab[..., 2][interior]))
        s_med = float(np.median(sat[interior]))
        feats["chrom_l_contrast"] = chromatin.l_median - float(lab[..., 0][spots].mean())
        feats["chrom_a_shift"] = float(lab[..., 1][spots].mean()) - a_med
        feats["chrom_b_shift"] = float(lab[..., 2][spots].mean()) - b_med
        feats["chrom_sat_shift"] = float(sat[spots].mean()) - s_med
    else:
        # Aucune tache : les écarts de couleur "tache − cellule" valent 0 par convention.
        feats.update(
            chrom_l_contrast=0.0, chrom_a_shift=0.0, chrom_b_shift=0.0, chrom_sat_shift=0.0
        )
    return feats
