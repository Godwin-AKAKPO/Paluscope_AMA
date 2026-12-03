"""Lecture d'images et empreintes cryptographiques.

Toutes les fonctions du projet travaillent sur un seul format interne :

    tableau NumPy de forme (H, W, 3), type uint8, ordre des canaux R, G, B

Ce module est le seul endroit où l'on convertit "n'importe quel fichier image"
vers ce format. Ainsi, le reste du code n'a jamais à se soucier du format
d'origine (PNG, JPEG, TIFF, niveaux de gris, transparence…).
"""

from __future__ import annotations

import hashlib
import io
from pathlib import Path

import numpy as np
from PIL import Image, UnidentifiedImageError

# Extensions acceptées lors du parcours d'un dossier de données.
SUPPORTED_EXTENSIONS: frozenset[str] = frozenset({".png", ".jpg", ".jpeg", ".tif", ".tiff", ".bmp"})

# Garde-fou contre les "bombes de décompression" : un petit fichier PNG peut
# déclarer une image gigantesque et saturer la mémoire. 50 millions de pixels
# (≈ 7000 × 7000) couvrent largement une photo de frottis.
MAX_PIXELS: int = 50_000_000


class ImageLoadError(ValueError):
    """Le fichier n'est pas une image lisible (corrompu, format inconnu, trop grand…)."""


def sha256_bytes(data: bytes) -> str:
    """Empreinte SHA-256 d'un contenu binaire, en hexadécimal (64 caractères).

    Deux fichiers ont la même empreinte si et seulement si (en pratique) ils ont
    exactement le même contenu : c'est ainsi que l'on détecte les doublons.
    """
    return hashlib.sha256(data).hexdigest()


def sha256_file(path: str | Path, chunk_size: int = 1 << 16) -> str:
    """Empreinte SHA-256 d'un fichier, lu par blocs de 64 Ko pour limiter la mémoire."""
    hasher = hashlib.sha256()
    with open(path, "rb") as handle:
        while chunk := handle.read(chunk_size):
            hasher.update(chunk)
    return hasher.hexdigest()


def load_image_rgb(source: str | Path | bytes) -> np.ndarray:
    """Charge une image (chemin ou octets) et la renvoie en RGB uint8 (H, W, 3).

    Conversions appliquées selon le mode de l'image d'origine :
      - "RGB"            : inchangée ;
      - "L" (gris), "1"  : le canal unique est recopié trois fois ;
      - "RGBA", "LA", "P": la transparence est posée sur un fond NOIR, la
        convention du dataset NIH (cellule détourée sur fond noir) ;
      - autres (CMYK, I;16…) : conversion RGB standard de Pillow.

    Lève
    ----
    ImageLoadError
        si le contenu n'est pas une image décodable ou dépasse MAX_PIXELS.
    """
    try:
        raw = source if isinstance(source, bytes) else Path(source).read_bytes()
        with Image.open(io.BytesIO(raw)) as img:
            # Vérifie la taille déclarée AVANT de décoder les pixels.
            if img.width * img.height > MAX_PIXELS:
                raise ImageLoadError(
                    f"Image trop grande : {img.width}×{img.height} pixels (maximum {MAX_PIXELS:,})."
                )
            img.load()  # force le décodage complet : détecte les fichiers tronqués
            if img.mode in ("RGBA", "LA", "P"):
                rgba = img.convert("RGBA")
                background = Image.new("RGBA", rgba.size, (0, 0, 0, 255))
                rgb_img = Image.alpha_composite(background, rgba).convert("RGB")
            else:
                rgb_img = img.convert("RGB")
            rgb = np.asarray(rgb_img, dtype=np.uint8)
    except ImageLoadError:
        raise
    except (UnidentifiedImageError, OSError, ValueError, SyntaxError) as exc:
        # UnidentifiedImageError : format inconnu ; OSError : fichier tronqué ou
        # illisible ; SyntaxError : certains en-têtes corrompus (PNG notamment).
        raise ImageLoadError(f"Fichier image illisible : {exc}") from exc

    if rgb.ndim != 3 or rgb.shape[2] != 3 or rgb.shape[0] < 2 or rgb.shape[1] < 2:
        raise ImageLoadError(f"Dimensions d'image inattendues : {rgb.shape}")
    # np.asarray sur une image Pillow peut renvoyer un tableau en lecture seule ;
    # une copie contiguë évite toute surprise lors des traitements suivants.
    return np.ascontiguousarray(rgb)
