"""Features colorimétriques : la COULEUR de la cellule (familles `color_` et `hist_`).

Toutes les statistiques sont calculées sur les seuls pixels de la cellule.

Intuition : la chromatine du parasite prend une teinte violette sous Giemsa,
alors que le cytoplasme du globule est rose pâle. Une cellule parasitée a donc
en moyenne une teinte, une saturation et une dispersion de couleurs différentes.

Point mathématique — la teinte H est un ANGLE (0 = 360° = rouge). Une moyenne
arithmétique est fausse : la moyenne de 350° et 10° donnerait 180° (cyan) au
lieu de 0° (rouge). On utilise la moyenne CIRCULAIRE :
    C = moyenne(cos θ),   S = moyenne(sin θ)
    R = √(C² + S²) ∈ [0, 1]  : R ≈ 1 si toutes les teintes sont proches,
                               R ≈ 0 si elles sont dispersées sur le cercle.
On fournit C et S (et non l'angle lui-même) au modèle : ils sont continus, sans
"saut" entre 359° et 0°.
"""

from __future__ import annotations

import numpy as np

from ..color import rgb_to_gray01, rgb_to_hsv01, rgb_to_lab

EPS = 1e-8


def _skew_kurtosis(x: np.ndarray) -> tuple[float, float]:
    """Asymétrie (moment d'ordre 3) et aplatissement en excès (ordre 4).

        skew = E[(x−μ)³] / σ³      kurtosis = E[(x−μ)⁴] / σ⁴ − 3

    Si σ est quasi nul (cellule uniforme), ces quantités ne sont pas définies :
    on renvoie 0 plutôt qu'une valeur numériquement instable.
    """
    mu = x.mean()
    sigma = x.std()
    if sigma < 1e-6:
        return 0.0, 0.0
    z = (x - mu) / sigma
    return float((z**3).mean()), float((z**4).mean() - 3.0)


def compute_colorimetric_features(rgb: np.ndarray, cell_mask: np.ndarray) -> dict[str, float]:
    """Statistiques de couleur dans RGB, HSV, L*a*b* et du gris, sur la cellule."""
    feats: dict[str, float] = {}

    # --- RGB (échelle 0–255) -------------------------------------------------
    pix_rgb = rgb[cell_mask].astype(np.float64)  # (N, 3)
    for idx, name in enumerate("rgb"):
        feats[f"color_{name}_mean"] = float(pix_rgb[:, idx].mean())
        feats[f"color_{name}_std"] = float(pix_rgb[:, idx].std())

    r, g, b = (feats["color_r_mean"], feats["color_g_mean"], feats["color_b_mean"])
    # Ratios : insensibles (en partie) à un changement global de luminosité,
    # car multiplier R, G et B par un même facteur ne les change pas.
    feats["color_ratio_r_gb"] = r / (g + b + EPS)
    feats["color_ratio_b_r"] = b / (r + EPS)
    feats["color_norm_diff_rg"] = (r - g) / (r + g + EPS)

    # --- HSV ------------------------------------------------------------------
    hsv = rgb_to_hsv01(rgb)[cell_mask].astype(np.float64)
    theta = hsv[:, 0] * 2.0 * np.pi  # teinte en radians
    c, s = np.cos(theta).mean(), np.sin(theta).mean()
    feats["color_hue_cos_mean"] = float(c)
    feats["color_hue_sin_mean"] = float(s)
    feats["color_hue_concentration"] = float(np.hypot(c, s))
    feats["color_sat_mean"] = float(hsv[:, 1].mean())
    feats["color_sat_std"] = float(hsv[:, 1].std())
    feats["color_val_mean"] = float(hsv[:, 2].mean())
    feats["color_val_std"] = float(hsv[:, 2].std())

    # --- CIE L*a*b* -----------------------------------------------------------
    lab = rgb_to_lab(rgb)[cell_mask].astype(np.float64)
    for idx, name in enumerate(("l", "a", "b")):
        feats[f"color_lab_{name}_mean"] = float(lab[:, idx].mean())
        feats[f"color_lab_{name}_std"] = float(lab[:, idx].std())

    # --- Histogramme du gris (forme de la distribution des intensités) ------
    gray = rgb_to_gray01(rgb)[cell_mask].astype(np.float64)
    p05, p25, p50, p75, p95 = np.percentile(gray, [5, 25, 50, 75, 95])
    feats["hist_gray_p05"] = float(p05)
    feats["hist_gray_p50"] = float(p50)
    feats["hist_gray_p95"] = float(p95)
    feats["hist_gray_iqr"] = float(p75 - p25)  # écart interquartile
    # Une petite tache très sombre (chromatine) étire la queue GAUCHE de la
    # distribution : asymétrie négative et aplatissement élevé.
    skew, kurt = _skew_kurtosis(gray)
    feats["hist_gray_skewness"] = skew
    feats["hist_gray_kurtosis"] = kurt

    return feats
