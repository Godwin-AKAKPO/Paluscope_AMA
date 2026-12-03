"""Format d'erreur UNIQUE pour toute l'API, et son catalogue documenté.

Quelle que soit l'erreur, le client reçoit le même JSON :

    {
      "error": {
        "code": "UNSUPPORTED_IMAGE",           ← code stable, à tester côté client
        "message": "Fichier image illisible…", ← explication en français
        "details": {...}                        ← informations complémentaires (optionnel)
      }
    }

Le catalogue ERROR_CATALOG ci-dessous liste TOUS les codes possibles, avec leur
statut HTTP et un exemple. Il sert à générer la documentation Swagger de chaque
route (fonction `error_responses`) : un code ajouté ici apparaît dans Swagger.
"""

from __future__ import annotations

import logging
from typing import Any

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from pydantic import Field

from ..schemas.base import Schema

logger = logging.getLogger("paluscope_api")


class ErrorBody(Schema):
    """Contenu d'une erreur."""

    code: str = Field(
        description="Code d'erreur stable, en majuscules. C'est lui qu'un client "
        "doit tester (le message peut changer).",
        examples=["MODEL_NOT_FOUND"],
    )
    message: str = Field(
        description="Explication lisible en français.",
        examples=["Aucun modèle avec l'identifiant 'svm-2025'."],
    )
    details: dict[str, Any] | None = Field(
        default=None,
        description="Informations complémentaires, propres à chaque code (peut être `null`).",
    )


class ErrorResponse(Schema):
    """Enveloppe de TOUTES les réponses d'erreur de l'API."""

    error: ErrorBody = Field(description="Description de l'erreur.")


class ApiError(Exception):
    """Exception métier levée par les services et les routes.

    Exemple : raise ApiError(404, "MODEL_NOT_FOUND", "Modèle inconnu.", {"model_id": x})
    """

    def __init__(
        self, status_code: int, code: str, message: str, details: dict[str, Any] | None = None
    ):
        super().__init__(message)
        self.status_code = status_code
        self.code = code
        self.message = message
        self.details = details


# -----------------------------------------------------------------------------
# Catalogue : code → (statut HTTP, résumé, exemple de message, exemple de détails)
# -----------------------------------------------------------------------------
ERROR_CATALOG: dict[str, dict[str, Any]] = {
    "EMPTY_FILE": {
        "status": 400,
        "summary": "Fichier vide",
        "message": "Le fichier envoyé est vide.",
        "details": {"filename": "cellule.png"},
    },
    "MODEL_NOT_FOUND": {
        "status": 404,
        "summary": "Modèle inconnu",
        "message": "Aucun modèle avec l'identifiant 'svm-2025'.",
        "details": {
            "available": [
                "gradient_boosting-20261129_135559",
                "logistic_regression-20261129_135559",
            ]
        },
    },
    "DATASET_NOT_FOUND": {
        "status": 404,
        "summary": "Dataset inconnu",
        "message": "Dataset inconnu : 'malaria'.",
        "details": {"known": ["nih_malaria"]},
    },
    "DATASET_NOT_BUILT": {
        "status": 404,
        "summary": "Dataset pas encore construit",
        "message": "Le dataset 'nih_malaria' n'a pas encore été construit (`make dataset`).",
        "details": None,
    },
    "MODEL_INCOMPATIBLE": {
        "status": 409,
        "summary": "Modèle à ré-entraîner",
        "message": "Ce modèle a été entraîné avec une autre version des features : il doit "
        "être ré-entraîné.",
        "details": {"model_feature_version": "1.0.0", "server_feature_version": "2.0.0"},
    },
    "FILE_TOO_LARGE": {
        "status": 413,
        "summary": "Image trop volumineuse",
        "message": "Fichier trop volumineux (maximum 10.0 Mo).",
        "details": {"filename": "frottis.tif", "max_bytes": 10485760},
    },
    "BATCH_TOO_LARGE": {
        "status": 413,
        "summary": "Trop d'images dans le lot",
        "message": "Trop d'images : 120 (maximum 50).",
        "details": None,
    },
    "UNSUPPORTED_IMAGE": {
        "status": 415,
        "summary": "Pas une image lisible",
        "message": "Fichier image illisible : cannot identify image file",
        "details": {"filename": "notes.pdf"},
    },
    "INVALID_REQUEST": {
        "status": 422,
        "summary": "Paramètre manquant ou invalide",
        "message": "Paramètres de requête invalides.",
        "details": {"problems": [{"location": ["body", "file"], "message": "Field required"}]},
    },
    "NO_MODEL_AVAILABLE": {
        "status": 503,
        "summary": "Aucun modèle entraîné",
        "message": "Aucun modèle entraîné n'est disponible. Lancer `make train`.",
        "details": None,
    },
    "INTERNAL_ERROR": {
        "status": 500,
        "summary": "Erreur interne",
        "message": "Erreur interne du serveur.",
        "details": None,
    },
}

_STATUS_DESCRIPTIONS = {
    400: "Requête incohérente.",
    404: "Ressource introuvable.",
    409: "Conflit : le modèle n'est pas compatible avec ce serveur.",
    413: "Contenu trop volumineux.",
    415: "Le fichier envoyé n'est pas une image lisible.",
    422: "Paramètre manquant ou mal formé.",
    500: "Erreur interne inattendue (détail dans les logs du serveur).",
    503: "Service indisponible : aucun modèle à servir.",
}


def error_responses(*codes: str) -> dict[int | str, dict[str, Any]]:
    """Documentation Swagger des erreurs possibles d'une route.

    Exemple : responses=error_responses("MODEL_NOT_FOUND", "UNSUPPORTED_IMAGE")
    Les codes sont regroupés par statut HTTP ; s'il y en a plusieurs pour un même
    statut (ex. 404), Swagger propose une liste déroulante d'exemples.
    """
    by_status: dict[int, dict[str, Any]] = {}
    for code in codes:
        entry = ERROR_CATALOG[code]  # KeyError immédiate si le code n'est pas au catalogue
        by_status.setdefault(entry["status"], {})[code] = {
            "summary": f"{code} — {entry['summary']}",
            "value": {
                "error": {"code": code, "message": entry["message"], "details": entry["details"]}
            },
        }
    return {
        status: {
            "model": ErrorResponse,
            "description": _STATUS_DESCRIPTIONS[status]
            + " Codes possibles : "
            + ", ".join(f"`{c}`" for c in examples)
            + ".",
            "content": {"application/json": {"examples": examples}},
        }
        for status, examples in sorted(by_status.items())
    }


def _payload(code: str, message: str, details: dict | None = None) -> dict:
    return ErrorResponse(error=ErrorBody(code=code, message=message, details=details)).model_dump()


def register_error_handlers(app: FastAPI) -> None:
    """Branche les gestionnaires d'erreurs sur l'application."""

    @app.exception_handler(ApiError)
    async def handle_api_error(_: Request, exc: ApiError) -> JSONResponse:
        return JSONResponse(
            status_code=exc.status_code, content=_payload(exc.code, exc.message, exc.details)
        )

    @app.exception_handler(RequestValidationError)
    async def handle_validation(_: Request, exc: RequestValidationError) -> JSONResponse:
        # Erreur produite automatiquement par FastAPI quand un paramètre manque ou
        # a un mauvais type. On la reformate dans notre enveloppe commune.
        problems = [
            {"location": list(err.get("loc", [])), "message": err.get("msg", "")}
            for err in exc.errors()
        ]
        return JSONResponse(
            status_code=422,
            content=_payload(
                "INVALID_REQUEST", "Paramètres de requête invalides.", {"problems": problems}
            ),
        )

    @app.exception_handler(Exception)
    async def handle_unexpected(_: Request, exc: Exception) -> JSONResponse:
        # Le détail technique va dans les logs du serveur, pas dans la réponse.
        logger.exception("Erreur interne non gérée", exc_info=exc)
        return JSONResponse(
            status_code=500, content=_payload("INTERNAL_ERROR", "Erreur interne du serveur.")
        )
