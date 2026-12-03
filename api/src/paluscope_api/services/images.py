"""Lecture sécurisée des fichiers envoyés par les clients.

Un fichier reçu par une API publique ne doit jamais être cru sur parole :
  - sa TAILLE est limitée (on lit au plus max+1 octets : si on obtient max+1,
    le fichier est trop gros, sans avoir besoin de le lire en entier) ;
  - son TYPE n'est pas déduit de l'extension ni de l'en-tête Content-Type
    (faciles à falsifier), mais du décodage réel par Pillow ;
  - le nombre de pixels est borné (voir paluscope_core.io.MAX_PIXELS).
"""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np
from fastapi import UploadFile

from paluscope_core.io import ImageLoadError, load_image_rgb, sha256_bytes

from ..core.errors import ApiError


@dataclass(frozen=True)
class DecodedImage:
    filename: str | None
    sha256: str
    rgb: np.ndarray


def read_upload(upload: UploadFile, max_bytes: int) -> DecodedImage:
    """Lit un UploadFile, vérifie sa taille et le décode en RGB.

    Fonction SYNCHRONE : elle est appelée depuis des routes définies avec `def`
    (et non `async def`), que FastAPI exécute dans un pool de threads. Le calcul
    (décodage, features) ne bloque ainsi pas la boucle d'événements du serveur.
    """
    data = upload.file.read(max_bytes + 1)
    if len(data) > max_bytes:
        raise ApiError(
            413,
            "FILE_TOO_LARGE",
            f"Fichier trop volumineux (maximum {max_bytes / 1024 / 1024:.1f} Mo).",
            {"filename": upload.filename, "max_bytes": max_bytes},
        )
    if not data:
        raise ApiError(
            400, "EMPTY_FILE", "Le fichier envoyé est vide.", {"filename": upload.filename}
        )
    try:
        rgb = load_image_rgb(data)
    except ImageLoadError as exc:
        raise ApiError(415, "UNSUPPORTED_IMAGE", str(exc), {"filename": upload.filename}) from exc
    return DecodedImage(filename=upload.filename, sha256=sha256_bytes(data), rgb=rgb)
