"""Routes "catalogue" : registre des datasets et dictionnaire des features."""

from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, Path

from paluscope_core.features import FEATURE_FAMILIES, FEATURE_VERSION, family_of, feature_names
from paluscope_core.registry import DATASET_CATALOG
from paluscope_ml.common import read_json

from ..core.errors import ApiError, error_responses
from ..dependencies import SettingsDep
from ..openapi_docs import ok_response
from ..schemas.catalog import (
    DatasetDetailResponse,
    DatasetListResponse,
    DatasetSummary,
    FeatureCatalogResponse,
    FeatureFamily,
)

router = APIRouter()


@router.get(
    "/datasets",
    response_model=DatasetListResponse,
    responses=ok_response("list_datasets", "Catalogue des datasets."),
    tags=["Données"],
    summary="Lister les datasets",
    description=(
        "Datasets utilisés en Phase 2, avec leur provenance. `built = true` "
        "signifie que le dataset a été construit localement (`make dataset`) et que ses "
        "statistiques sont consultables via `GET /datasets/{dataset_id}`."
    ),
)
def list_datasets(settings: SettingsDep) -> DatasetListResponse:
    items = [
        DatasetSummary(
            dataset_id=key,
            name=info["name"],
            status=info["status"],
            role=info["role"],
            smear_type=info.get("smear_type"),
            references=info.get("references", []),
            built=(settings.processed_path / key / "manifest.json").is_file(),
        )
        for key, info in DATASET_CATALOG.items()
    ]
    return DatasetListResponse(datasets=items)


@router.get(
    "/datasets/{dataset_id}",
    response_model=DatasetDetailResponse,
    tags=["Données"],
    summary="Registre et statistiques d'un dataset construit",
    description=(
        "Provenance, licence, cohorte, nombre d'images lues / illisibles / doublons / "
        "éligibles, statuts qualité **par classe** (pour vérifier que le contrôle qualité "
        "n'est pas biaisé), et découpage **par patient** avec contrôle anti-fuite "
        "(`split.leaked_groups` doit être vide)."
    ),
    responses={
        **ok_response("get_dataset", "Registre et statistiques du dataset."),
        **error_responses("DATASET_NOT_FOUND", "DATASET_NOT_BUILT", "INVALID_REQUEST"),
    },
)
def get_dataset(
    settings: SettingsDep,
    dataset_id: Annotated[
        str,
        Path(description="Identifiant, ex. `nih_malaria`.", pattern=r"^[a-z0-9_]+$", max_length=64),
    ],
) -> DatasetDetailResponse:
    # On n'accepte que des identifiants du catalogue : jamais un chemin libre.
    if dataset_id not in DATASET_CATALOG:
        raise ApiError(
            404,
            "DATASET_NOT_FOUND",
            f"Dataset inconnu : '{dataset_id}'.",
            {"known": sorted(DATASET_CATALOG)},
        )
    manifest_path = settings.processed_path / dataset_id / "manifest.json"
    if not manifest_path.is_file():
        raise ApiError(
            404,
            "DATASET_NOT_BUILT",
            f"Le dataset '{dataset_id}' n'a pas encore été construit (`make dataset`).",
        )
    m = read_json(manifest_path)
    return DatasetDetailResponse(
        dataset_id=dataset_id,
        catalog=m.get("catalog") or DATASET_CATALOG[dataset_id],
        built_at_utc=m["created_at_utc"],
        feature_version=m["feature_version"],
        n_features=m["n_features"],
        counts=m["counts"],
        quality_by_class=m["quality_by_class"],
        split=m["split"],
        environment=m["environment"],
    )


@router.get(
    "/features",
    response_model=FeatureCatalogResponse,
    responses=ok_response("list_features", "Dictionnaire des features."),
    tags=["Données"],
    summary="Dictionnaire des features",
    description=(
        "Liste de toutes les features calculées par ce serveur, regroupées par famille, "
        "avec une description de leur calcul. `feature_version` doit être identique à "
        "celle d'un modèle pour qu'il puisse être servi."
    ),
)
def list_features() -> FeatureCatalogResponse:
    names = feature_names()
    families = [
        FeatureFamily(
            prefix=prefix,
            family=info["family"],
            description=info["description"],
            features=[n for n in names if family_of(n) == prefix],
        )
        for prefix, info in FEATURE_FAMILIES.items()
    ]
    return FeatureCatalogResponse(
        feature_version=FEATURE_VERSION, n_features=len(names), families=families
    )
