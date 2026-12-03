"""Routes de prédiction : une cellule, ou un lot de cellules."""

from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, File, Query, UploadFile

from ..core.errors import ApiError, error_responses
from ..dependencies import RegistryDep, SettingsDep
from ..openapi_docs import ok_response
from ..schemas.predictions import (
    BatchItem,
    BatchItemError,
    BatchResponse,
    BatchSummary,
    CellAnalysisResponse,
    Decision,
)
from ..services.analysis import DISCLAIMER, analyze_cell, model_ref
from ..services.images import read_upload

router = APIRouter(prefix="/predictions", tags=["Prédictions"])

# Paramètre commun : identifiant de modèle facultatif. Le motif n'autorise que
# lettres, chiffres, "_", "-" et "." : un identifiant ne peut pas contenir de
# "/" et donc pas désigner un chemin hors du dossier des modèles.
ModelIdQuery = Annotated[
    str | None,
    Query(
        description="Modèle à utiliser. Vide = modèle par défaut (champion).",
        pattern=r"^[A-Za-z0-9_.\-]+$",
        max_length=128,
        examples=["gradient_boosting-20261129_150212"],
    ),
]

_ANALYSIS_DOC = (
    "**Entrée attendue** : l'image d'**une seule cellule** (globule rouge), idéalement isolée "
    "sur fond noir comme dans le dataset NIH sur lequel les modèles ont appris.\n\n"
    "**Chaîne exécutée** : segmentation de la cellule → contrôle qualité → calcul des features "
    "(géométrie, couleur, texture, gradients, chromatine) → probabilité par le modèle → "
    "décision avec le seuil du modèle.\n\n"
    "**Décisions possibles** :\n"
    "- `PARASITE_SUSPECTE` : probabilité ≥ seuil ;\n"
    "- `AUCUN_PARASITE_DETECTE` : probabilité < seuil ;\n"
    "- `NON_INTERPRETABLE` : qualité `REJECTED`, aucune probabilité calculée.\n\n"
    "Lire le champ `warnings` avant d'interpréter un résultat. "
    "Ce résultat est une aide à la lecture, **pas un diagnostic**."
)


@router.post(
    "/cell",
    response_model=CellAnalysisResponse,
    summary="Analyser une cellule",
    description=_ANALYSIS_DOC,
    responses={
        **ok_response("predict_cell", "Analyse de la cellule."),
        **error_responses(
            "EMPTY_FILE",
            "MODEL_NOT_FOUND",
            "MODEL_INCOMPATIBLE",
            "FILE_TOO_LARGE",
            "UNSUPPORTED_IMAGE",
            "INVALID_REQUEST",
            "NO_MODEL_AVAILABLE",
        ),
    },
)
def predict_cell(
    registry: RegistryDep,
    settings: SettingsDep,
    file: Annotated[UploadFile, File(description="Image d'une cellule (PNG, JPEG, TIFF, BMP).")],
    model_id: ModelIdQuery = None,
    include_features: Annotated[
        bool, Query(description="Renvoyer aussi les valeurs des ~80 features calculées.")
    ] = False,
) -> CellAnalysisResponse:
    entry = registry.get(model_id)  # 404 / 409 / 503 si problème de modèle
    image = read_upload(file, settings.max_upload_bytes)  # 400 / 413 / 415 si problème de fichier
    return analyze_cell(image, entry, include_features)


@router.post(
    "/batch",
    response_model=BatchResponse,
    summary="Analyser un lot de cellules",
    description=(
        "Même analyse que `POST /predictions/cell`, pour plusieurs images en une requête "
        "(champ `files` répété).\n\n"
        "Une image en erreur (illisible, trop grande) **n'interrompt pas** le lot : elle "
        "apparaît avec un objet `error` à sa position, les autres sont analysées normalement. "
        "Le bloc `summary` donne le décompte par décision.\n\n" + _ANALYSIS_DOC
    ),
    responses={
        **ok_response("predict_batch", "Analyse de chaque image du lot."),
        **error_responses(
            "MODEL_NOT_FOUND",
            "MODEL_INCOMPATIBLE",
            "BATCH_TOO_LARGE",
            "INVALID_REQUEST",
            "NO_MODEL_AVAILABLE",
        ),
    },
)
def predict_batch(
    registry: RegistryDep,
    settings: SettingsDep,
    files: Annotated[
        list[UploadFile], File(description="Images de cellules (une par champ `files`).")
    ],
    model_id: ModelIdQuery = None,
    include_features: Annotated[bool, Query(description="Renvoyer les features.")] = False,
) -> BatchResponse:
    if len(files) > settings.max_batch_size:
        raise ApiError(
            413,
            "BATCH_TOO_LARGE",
            f"Trop d'images : {len(files)} (maximum {settings.max_batch_size}).",
        )
    entry = registry.get(model_id)

    items: list[BatchItem] = []
    for index, upload in enumerate(files):
        try:
            image = read_upload(upload, settings.max_upload_bytes)
            items.append(
                BatchItem(index=index, result=analyze_cell(image, entry, include_features))
            )
        except ApiError as exc:  # erreur propre à CETTE image : on la consigne et on continue
            items.append(
                BatchItem(
                    index=index,
                    error=BatchItemError(
                        filename=upload.filename, code=exc.code, message=exc.message
                    ),
                )
            )

    decisions = [it.result.prediction.decision for it in items if it.result]
    return BatchResponse(
        model=model_ref(entry),
        summary=BatchSummary(
            n_images=len(items),
            n_errors=sum(1 for it in items if it.error),
            n_parasite_suspecte=decisions.count(Decision.PARASITE_SUSPECTE),
            n_aucun_parasite=decisions.count(Decision.AUCUN_PARASITE_DETECTE),
            n_non_interpretable=decisions.count(Decision.NON_INTERPRETABLE),
        ),
        items=items,
        disclaimer=DISCLAIMER,
    )
