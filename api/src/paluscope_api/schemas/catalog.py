"""Schémas "catalogue" : état du service, datasets, features."""

from __future__ import annotations

from pydantic import Field

from .base import Schema
from .common import SplitCounts, SplitRates


class HealthResponse(Schema):
    """Réponse de `GET /api/v1/health`."""

    status: str = Field(
        description="`ok` : au moins un modèle compatible peut être servi. "
        "`degraded` : l'API répond mais ne peut pas prédire.",
        examples=["ok"],
    )
    api_version: str = Field(description="Version de l'API.", examples=["0.1.0"])
    feature_version: str = Field(
        description="Version du calcul des features de ce serveur.", examples=["2.0.0"]
    )
    models_available: int = Field(
        description="Nombre de modèles trouvés sur le disque.", examples=[6]
    )
    default_model_id: str | None = Field(
        description="Modèle servi par défaut ; `null` si aucun.",
        examples=["gradient_boosting-20261129_135559"],
    )


class DatasetCatalogEntry(Schema):
    """Fiche d'un dataset (provenance et rôle dans le projet).

    Les champs détaillés ne sont renseignés que pour les datasets déjà ingérés.
    """

    name: str = Field(description="Nom officiel.", examples=["NIH/NLM Malaria Cell Images"])
    status: str = Field(description="État du dataset dans le projet.", examples=["ingéré"])
    role: str = Field(description="Rôle dans le protocole expérimental.")
    smear_type: str | None = Field(
        default=None,
        description="`thin` (frottis mince), `thick` (goutte épaisse) ou les deux.",
        examples=["thin"],
    )
    unit: str | None = Field(default=None, description="Ce que représente une image.")
    labels: dict[str, int] | None = Field(
        default=None,
        description="Dossier → étiquette.",
        examples=[{"Parasitized": 1, "Uninfected": 0}],
    )
    species: str | None = Field(
        default=None, description="Espèce de Plasmodium.", examples=["Plasmodium falciparum"]
    )
    acquisition: str | None = Field(
        default=None, description="Lieu, appareil, coloration, annotation."
    )
    cohort: str | None = Field(
        default=None,
        description="Patients inclus.",
        examples=["200 patients : 150 infectés, 50 sains."],
    )
    expected_images: int | None = Field(
        default=None, description="Nombre d'images publié.", examples=[27558]
    )
    license: str | None = Field(default=None, description="Conditions d'utilisation.")
    references: list[str] = Field(default_factory=list, description="Sources (URL).")
    patient_id_source: str | None = Field(
        default=None, description="D'où vient l'identifiant patient."
    )


class DatasetSummary(Schema):
    """Une ligne de la liste des datasets."""

    dataset_id: str = Field(
        description="Identifiant à utiliser dans `GET /api/v1/datasets/{dataset_id}`.",
        examples=["nih_malaria"],
    )
    name: str = Field(description="Nom officiel.", examples=["NIH/NLM Malaria Cell Images"])
    status: str = Field(description="État du dataset dans le projet.", examples=["ingéré"])
    role: str = Field(description="Rôle dans le protocole expérimental.")
    smear_type: str | None = Field(default=None, description="Type de frottis.", examples=["thin"])
    references: list[str] = Field(default_factory=list, description="Sources (URL).")
    built: bool = Field(
        description="`true` si `data/processed/<id>/manifest.json` existe "
        "(dataset construit par `make dataset`)."
    )


class DatasetListResponse(Schema):
    """Réponse de `GET /api/v1/datasets`."""

    datasets: list[DatasetSummary] = Field(description="Datasets du cahier des charges.")


class DatasetCounts(Schema):
    """Comptes produits lors de la construction du dataset."""

    images_scanned: int = Field(description="Images trouvées dans les dossiers.", examples=[27558])
    unreadable: int = Field(description="Fichiers impossibles à décoder.", examples=[0])
    duplicates: int = Field(description="Doublons exacts (même SHA-256), exclus.", examples=[0])
    label_conflicts: int = Field(
        description="Même image sous deux étiquettes différentes.", examples=[0]
    )
    missing_patient_id: int = Field(
        description="Images sans identifiant patient, exclues.", examples=[0]
    )
    eligible: int = Field(description="Images retenues pour l'apprentissage.", examples=[27558])
    patients: int = Field(description="Nombre de patients distincts.", examples=[200])
    per_class: dict[str, int] = Field(
        description="Nombre d'images par classe.",
        examples=[{"Parasitized": 13779, "Uninfected": 13779}],
    )


class SplitReportOut(Schema):
    """Découpage train / validation / test par patient et contrôle anti-fuite."""

    group_column: str = Field(
        description="Colonne jamais coupée entre partitions.", examples=["patient_id"]
    )
    seed: int = Field(description="Graine aléatoire (découpage reproductible).", examples=[42])
    ratios: dict[str, float] = Field(
        description="Proportions de PATIENTS visées.",
        examples=[{"train": 0.7, "val": 0.15, "test": 0.15}],
    )
    groups_per_split: SplitCounts = Field(description="Patients par partition.")
    rows_per_split: SplitCounts = Field(description="Cellules par partition.")
    positive_rate_per_split: SplitRates = Field(
        description="Part de cellules parasitées par partition."
    )
    leaked_groups: list[str] = Field(
        description="Patients présents dans plusieurs partitions. Doit toujours être vide.",
        examples=[[]],
    )


class DatasetDetailResponse(Schema):
    """Réponse de `GET /api/v1/datasets/{dataset_id}`."""

    dataset_id: str = Field(description="Identifiant.", examples=["nih_malaria"])
    catalog: DatasetCatalogEntry = Field(description="Provenance, licence, acquisition, cohorte.")
    built_at_utc: str = Field(
        description="Date de construction (UTC, ISO 8601).", examples=["2026-11-29T13:32:10+00:00"]
    )
    feature_version: str = Field(description="Version des features calculées.", examples=["2.0.0"])
    n_features: int = Field(description="Nombre de features par image.", examples=[78])
    counts: DatasetCounts = Field(description="Images lues, exclues, retenues.")
    quality_by_class: dict[str, dict[str, int]] = Field(
        description="Statuts qualité par classe. Sert à vérifier que le contrôle qualité n'est "
        "pas corrélé à l'étiquette (ce qui serait un biais).",
        examples=[
            {
                "Parasitized": {"ACCEPTABLE": 13778, "WARNING": 1},
                "Uninfected": {"ACCEPTABLE": 13762, "WARNING": 17},
            }
        ],
    )
    split: SplitReportOut = Field(description="Découpage par patient.")
    environment: dict[str, str] = Field(description="Versions logicielles lors de la construction.")


class FeatureFamily(Schema):
    """Une famille de features (même préfixe, même idée)."""

    prefix: str = Field(description="Préfixe commun des noms.", examples=["chrom_"])
    family: str = Field(description="Nom de la famille.", examples=["Chromatine"])
    description: str = Field(description="Ce que mesure la famille et comment.")
    features: list[str] = Field(
        description="Noms des features de la famille.",
        examples=[["chrom_n_blobs", "chrom_area_ratio"]],
    )


class FeatureCatalogResponse(Schema):
    """Réponse de `GET /api/v1/features`."""

    feature_version: str = Field(description="Version du calcul des features.", examples=["2.0.0"])
    n_features: int = Field(description="Nombre total de features.", examples=[78])
    families: list[FeatureFamily] = Field(description="Features regroupées par famille.")
