"""Conversions d'espaces couleur, toutes normalisées dans des plages documentées.

Pourquoi plusieurs espaces ?
  - RGB   : ce que mesure le capteur, mais luminosité et teinte y sont mélangées.
  - HSV   : sépare la teinte (H), la saturation (S) et la luminosité (V).
            Utile pour repérer le violet/magenta du colorant de Giemsa.
  - L*a*b*: espace "perceptuel" de la CIE. L* = clarté, a* = axe vert→rouge,
            b* = axe bleu→jaune. Une même distance y correspond à peu près à
            une même différence perçue par l'œil : idéal pour comparer des
            colorations entre laboratoires.

Convention de ce module (valeurs renvoyées en float32) :
  gray  ∈ [0, 1]
  H, S, V ∈ [0, 1]   (H = 0 rouge, 1/3 vert, 2/3 bleu, ~0.83 magenta)
  L* ∈ [0, 100],  a* ∈ [-128, 127],  b* ∈ [-128, 127]   (unités CIE réelles)
"""

from __future__ import annotations

import cv2
import numpy as np


def rgb_to_gray01(rgb: np.ndarray) -> np.ndarray:
    """Luminance en niveaux de gris dans [0, 1].

    Formule ITU-R BT.601 (celle d'OpenCV et de la plupart des logiciels) :
        Y = 0.299·R + 0.587·G + 0.114·B
    Le vert pèse le plus car l'œil humain y est le plus sensible.
    """
    gray = cv2.cvtColor(rgb, cv2.COLOR_RGB2GRAY)  # uint8 dans [0, 255]
    return gray.astype(np.float32) / 255.0


def rgb_to_hsv01(rgb: np.ndarray) -> np.ndarray:
    """Conversion RGB → HSV avec les trois canaux ramenés dans [0, 1].

    OpenCV code H sur [0, 179] (degrés / 2, pour tenir dans un octet) et S, V
    sur [0, 255]. On divise donc H par 180 et S, V par 255.
    """
    hsv = cv2.cvtColor(rgb, cv2.COLOR_RGB2HSV).astype(np.float32)
    hsv[..., 0] /= 180.0
    hsv[..., 1:] /= 255.0
    return hsv


def rgb_to_lab(rgb: np.ndarray) -> np.ndarray:
    """Conversion RGB → CIE L*a*b* en unités réelles.

    Avec une entrée float32 dans [0, 1], OpenCV renvoie directement
    L* ∈ [0, 100] et a*, b* centrés sur 0 (contrairement à l'entrée uint8 qui
    renvoie des valeurs décalées et compressées sur [0, 255]).
    """
    rgb01 = rgb.astype(np.float32) / 255.0
    return cv2.cvtColor(rgb01, cv2.COLOR_RGB2LAB)
