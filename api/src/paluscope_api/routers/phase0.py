"""Route de démonstration de la Phase 0 : la « lecture d'un frottis » de l'app Streamlit V0.

Le calcul est fait par le code d'origine de la Phase 0 (package `paluscope_api.phase0`,
recopié sans modification). La route renvoie les images de chaque étape et le rapport,
pour que la page React « Phase 0 » affiche exactement la même chose que Streamlit.
"""

from __future__ import annotations

import base64
import io
from typing import Annotated

import numpy as np
from fastapi import APIRouter, File, Form, UploadFile
from PIL import Image, UnidentifiedImageError

from paluscope_core.io import MAX_PIXELS

from ..core.errors import ApiError, error_responses
from ..dependencies import SettingsDep
from ..openapi_docs import ok_response
from ..phase0.candidates import candidate_stages, overlay_candidates
from ..phase0.preprocess import to_gray
from ..phase0.quality import threshold_manual, threshold_otsu_mask
from ..phase0.report import build_report
from ..schemas.phase0 import Phase0Histogram, Phase0Images, Phase0Response

router = APIRouter(tags=["Phase 0"])


def _png(image: np.ndarray, clamp: bool = False) -> str:
    """Encode une image en data URL PNG, comme `st.image` l'affichait.

    Images float (clamp=True) : bornées à [0, 1] puis multipliées par 255, la
    conversion que fait Streamlit.
    """
    if clamp:
        image = (np.clip(image.astype(np.float64), 0.0, 1.0) * 255).astype(np.uint8)
    buffer = io.BytesIO()
    Image.fromarray(np.ascontiguousarray(image)).save(buffer, format="PNG")
    return "data:image/png;base64," + base64.b64encode(buffer.getvalue()).decode("ascii")


def _read_rgb(upload: UploadFile, max_bytes: int) -> np.ndarray:
    """Lecture comme dans l'app Streamlit : `Image.open(...).convert("RGB")`."""
    data = upload.file.read(max_bytes + 1)
    if len(data) > max_bytes:
        raise ApiError(
            413,
            "FILE_TOO_LARGE",
            f"Fichier trop volumineux (maximum {max_bytes / 1024 / 1024:.1f} Mo).",
            {"filename": upload.filename, "max_bytes": max_bytes},
        )
    if not data:
        raise ApiError(400, "EMPTY_FILE", "Le fichier envoyé est vide.", {"filename": upload.filename})
    try:
        with Image.open(io.BytesIO(data)) as pil:
            if pil.width * pil.height > MAX_PIXELS:
                raise ApiError(
                    415,
                    "UNSUPPORTED_IMAGE",
                    f"Image trop grande : {pil.width}×{pil.height} pixels.",
                    {"filename": upload.filename},
                )
            return np.asarray(pil.convert("RGB"))
    except (UnidentifiedImageError, OSError) as exc:
        raise ApiError(
            415, "UNSUPPORTED_IMAGE", "Le fichier n'est pas une image lisible.", {"filename": upload.filename}
        ) from exc


def _json_safe(value):
    if isinstance(value, dict):
        return {k: _json_safe(v) for k, v in value.items() if not str(k).startswith("_")}
    if isinstance(value, (list, tuple)):
        return [_json_safe(v) for v in value]
    if isinstance(value, np.integer):
        return int(value)
    if isinstance(value, np.floating):
        return float(value)
    return value


@router.post(
    "/phase0/analyze",
    response_model=Phase0Response,
    summary="Phase 0 : lire une image de frottis (démo V0)",
    description=(
        "Rejoue la démo Streamlit de la **Phase 0** avec son code d'origine : image RGB, "
        "niveaux de gris, seuillage manuel et d'Otsu, histogramme, canaux HSV, cellule, "
        "pixels magenta, masque nettoyé, zones candidates, puis la fiche de lecture "
        "(rapport `build_report` et ses phrases d'interprétation).\n\n"
        "Aucune classification, aucun modèle : vision classique uniquement. "
        "**Ce n'est pas un diagnostic médical.**"
    ),
    responses={
        **ok_response("phase0_analyze", "Images des étapes et rapport de la Phase 0."),
        **error_responses("EMPTY_FILE", "FILE_TOO_LARGE", "UNSUPPORTED_IMAGE", "INVALID_REQUEST"),
    },
)
def analyze_phase0(
    settings: SettingsDep,
    file: Annotated[UploadFile, File(description="Image de frottis ou de cellule (PNG, JPEG).")],
    threshold: Annotated[
        float, Form(ge=0.0, le=1.0, description="Seuil manuel sur l'image en gris (0 à 1). Défaut : 0,45.")
    ] = 0.45,
) -> Phase0Response:
    rgb = _read_rgb(file, settings.max_upload_bytes)
    source = file.filename or "upload"

    gray = to_gray(rgb)
    report = build_report(rgb, source=source)
    stages = candidate_stages(rgb)
    hsv = stages["hsv"]
    bin_manual = threshold_manual(gray, threshold)
    t_otsu, bin_otsu = threshold_otsu_mask(gray)
    counts, edges = np.histogram(gray.ravel(), bins=64, range=(0, 1))

    return Phase0Response(
        source=source,
        shape=list(rgb.shape),
        dtype=str(rgb.dtype),
        threshold_manual=threshold,
        threshold_otsu=t_otsu,
        images=Phase0Images(
            rgb=_png(rgb),
            gray=_png(gray, clamp=True),
            manual=_png(bin_manual.astype(float), clamp=True),
            otsu=_png(bin_otsu.astype(float), clamp=True),
            hue=_png(hsv[:, :, 0], clamp=True),
            saturation=_png(hsv[:, :, 1], clamp=True),
            value=_png(hsv[:, :, 2], clamp=True),
            cell=_png(stages["cell"].astype(float), clamp=True),
            color=_png(stages["color"].astype(float), clamp=True),
            mask=_png(stages["mask"].astype(float), clamp=True),
            overlay=_png(overlay_candidates(rgb, stages["mask"])),
        ),
        histogram=Phase0Histogram(counts=counts.tolist(), edges=edges.tolist()),
        report=_json_safe(report),
    )
