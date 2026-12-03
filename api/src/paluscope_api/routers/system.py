"""Route d'état du service."""

from __future__ import annotations

from fastapi import APIRouter

from paluscope_core.features import FEATURE_VERSION

from .. import __version__
from ..dependencies import RegistryDep
from ..openapi_docs import ok_response
from ..schemas.catalog import HealthResponse

router = APIRouter(tags=["Système"])


@router.get(
    "/health",
    response_model=HealthResponse,
    responses=ok_response("health", "État du service."),
    summary="État du service",
    description=(
        "Indique si l'API fonctionne et si un modèle peut être servi.\n\n"
        "- `status = ok` : au moins un modèle compatible est disponible ;\n"
        "- `status = degraded` : l'API répond, mais aucune prédiction n'est possible "
        "(aucun modèle entraîné, ou modèle par défaut incompatible).\n\n"
        "Route légère, sans calcul : idéale pour une supervision automatique."
    ),
)
def health(registry: RegistryDep) -> HealthResponse:
    default_id = registry.default_id
    servable = default_id is not None and registry.entries[default_id].compatible
    return HealthResponse(
        status="ok" if servable else "degraded",
        api_version=__version__,
        feature_version=FEATURE_VERSION,
        models_available=len(registry.entries),
        default_model_id=default_id,
    )
