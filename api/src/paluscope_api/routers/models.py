"""Routes de consultation des modèles entraînés (résultats de la Phase 2)."""

from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, Path

from paluscope_core.features import FEATURE_VERSION

from ..core.errors import error_responses
from ..dependencies import RegistryDep
from ..openapi_docs import ok_response
from ..schemas.models import ModelCardResponse, ModelListResponse, ModelSummary

router = APIRouter(prefix="/models", tags=["Modèles"])


@router.get(
    "",
    response_model=ModelListResponse,
    responses=ok_response("list_models", "Tableau comparatif des modèles."),
    summary="Comparer les modèles entraînés",
    description=(
        "Tableau comparatif des modèles présents dans `artifacts/models/` : un par algorithme "
        "et par entraînement.\n\n"
        "- `val_roc_auc` : critère de choix du **champion** (mesuré sur la validation) ;\n"
        "- `test_metrics` : performance finale sur des **patients jamais vus** "
        "(précision, sensibilité, spécificité, F1, ROC-AUC, matrice de confusion).\n\n"
        "Le test ne sert jamais à choisir : il ne fait que rapporter."
    ),
)
def list_models(registry: RegistryDep) -> ModelListResponse:
    rows = []
    for entry in registry.entries.values():
        card = entry.card
        test = card["evaluation"]["test"]
        rows.append(
            ModelSummary(
                model_id=entry.model_id,
                display_name=card["display_name"],
                algorithm=card["algorithm"],
                created_at_utc=card["created_at_utc"],
                feature_version=card["feature_version"],
                is_champion=entry.model_id == registry.champion_id,
                is_default=entry.model_id == registry.default_id,
                compatible=entry.compatible,
                threshold=entry.threshold,
                val_roc_auc=card["evaluation"]["val"]["metrics"]["roc_auc"],
                test_metrics=test["metrics"],
            )
        )
    rows.sort(key=lambda r: -r.val_roc_auc)
    return ModelListResponse(
        current_feature_version=FEATURE_VERSION,
        champion_model_id=registry.champion_id,
        default_model_id=registry.default_id,
        models=rows,
    )


@router.post(
    "/reload",
    response_model=ModelListResponse,
    responses=ok_response("list_models", "Modèles trouvés après relecture du disque."),
    summary="Relire les modèles sur le disque",
    description=(
        "À appeler après un nouvel entraînement (`make train`) pour que l'API voie les "
        "nouveaux modèles sans redémarrer.\n\n"
        "⚠️ Route d'administration, non protégée : à réserver à un usage local tant que "
        "l'API n'a pas d'authentification."
    ),
)
def reload_models(registry: RegistryDep) -> ModelListResponse:
    registry.refresh()
    return list_models(registry)


@router.get(
    "/{model_id}",
    response_model=ModelCardResponse,
    summary="Model card d'un modèle",
    description=(
        "Toute la traçabilité d'un modèle : algorithme, hyperparamètres testés et retenus, "
        "résultats de validation croisée, seuil de décision, métriques et courbe ROC sur "
        "validation et test, importance des features, données d'entraînement (empreinte "
        "SHA-256 du fichier de features), versions logicielles.\n\n"
        "Utiliser `champion` comme identifiant pour obtenir le modèle champion."
    ),
    responses={
        **ok_response("get_model", "Model card complète."),
        **error_responses("MODEL_NOT_FOUND", "INVALID_REQUEST", "NO_MODEL_AVAILABLE"),
    },
)
def get_model(
    registry: RegistryDep,
    model_id: Annotated[
        str,
        Path(
            description="Identifiant du modèle, ou `champion`.",
            pattern=r"^[A-Za-z0-9_.\-]+$",
            max_length=128,
        ),
    ],
) -> ModelCardResponse:
    target = registry.champion_id if model_id == "champion" else model_id
    entry = registry.get(target, load=False)  # load=False : pas besoin du .joblib ici
    return ModelCardResponse.model_validate(
        {
            **entry.card,
            "is_champion": entry.model_id == registry.champion_id,
            "compatible": entry.compatible,
        }
    )
