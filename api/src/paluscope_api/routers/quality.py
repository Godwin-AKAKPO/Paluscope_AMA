"""Route du contrôle qualité seul (livrable "Quality Analyzer")."""

from __future__ import annotations

import time
from typing import Annotated

from fastapi import APIRouter, File, UploadFile

from paluscope_core.quality import assess_quality

from ..core.errors import error_responses
from ..dependencies import SettingsDep
from ..openapi_docs import ok_response
from ..schemas.quality import QualityReportOut, QualityResponse
from ..services.images import read_upload

router = APIRouter(tags=["Qualité"])


@router.post(
    "/quality",
    response_model=QualityResponse,
    summary="Contrôler la qualité technique d'une image",
    description=(
        "Mesure la qualité de prise de vue d'une image de cellule, **sans** la classer.\n\n"
        "Étapes : isolement de la cellule (masque), puis sur ses seuls pixels : netteté "
        "(variance du Laplacien), luminosité, contraste RMS et de Michelson, pourcentages "
        "de pixels surexposés et sous-exposés.\n\n"
        "**Statuts** : `ACCEPTABLE`, `WARNING` (exploitable avec réserve), `REJECTED` "
        "(inexploitable — ce n'est **pas** un résultat négatif).\n\n"
        "Formats acceptés : PNG, JPEG, TIFF, BMP (détection par décodage réel)."
    ),
    responses={
        **ok_response("quality", "Rapport qualité de l'image."),
        **error_responses("EMPTY_FILE", "FILE_TOO_LARGE", "UNSUPPORTED_IMAGE", "INVALID_REQUEST"),
    },
)
def check_quality(
    settings: SettingsDep,
    file: Annotated[UploadFile, File(description="Image d'une cellule (PNG, JPEG, TIFF, BMP).")],
) -> QualityResponse:
    started = time.perf_counter()
    image = read_upload(file, settings.max_upload_bytes)
    report = assess_quality(image.rgb)
    return QualityResponse(
        filename=image.filename,
        sha256=image.sha256,
        quality=QualityReportOut.model_validate(report.to_dict()),
        processing_ms=round((time.perf_counter() - started) * 1000, 2),
    )
