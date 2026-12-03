"""Schémas des modèles entraînés (routes GET /api/v1/models...).

Les formules des métriques sont détaillées dans ml/src/paluscope_ml/evaluate.py.
"""

from __future__ import annotations

from typing import Any

from pydantic import Field

from .base import Schema
from .common import SplitCounts


class ClassificationMetrics(Schema):
    """Métriques de classification sur une partition (classe positive = parasitée).

    Les métriques de seuil (sensibilité, spécificité…) utilisent le seuil du modèle ;
    le ROC-AUC n'en dépend pas.
    """

    tp: int = Field(description="Vrais positifs : cellules parasitées détectées.", examples=[1218])
    fp: int = Field(description="Faux positifs : cellules saines signalées à tort.", examples=[68])
    tn: int = Field(description="Vrais négatifs : cellules saines reconnues.", examples=[2000])
    fn: int = Field(description="Faux négatifs : cellules parasitées manquées.", examples=[69])
    accuracy: float = Field(
        description="(TP + TN) / total. Trompeuse si les classes sont déséquilibrées.",
        examples=[0.959],
    )
    sensitivity: float = Field(
        description="Sensibilité (rappel) = TP / (TP + FN) : part des "
        "cellules parasitées détectées.",
        examples=[0.946],
    )
    specificity: float = Field(
        description="Spécificité = TN / (TN + FP) : part des cellules saines reconnues.",
        examples=[0.967],
    )
    precision: float = Field(
        description="Précision (valeur prédictive positive) = TP / (TP + "
        "FP) : part des alertes justifiées.",
        examples=[0.947],
    )
    f1: float = Field(
        description="F1 = 2·précision·sensibilité / (précision + sensibilité).", examples=[0.947]
    )
    roc_auc: float = Field(
        description="Aire sous la courbe ROC : probabilité qu'une cellule "
        "parasitée reçoive un score plus élevé qu'une saine. "
        "0,5 = hasard, 1 = parfait.",
        examples=[0.9898],
    )


class RocCurve(Schema):
    """Points de la courbe ROC (au plus 101, pour l'affichage)."""

    fpr: list[float] = Field(
        description="Taux de faux positifs = 1 − spécificité (axe x).", examples=[[0.0, 0.033, 1.0]]
    )
    tpr: list[float] = Field(
        description="Taux de vrais positifs = sensibilité (axe y).", examples=[[0.0, 0.946, 1.0]]
    )
    thresholds: list[float] = Field(
        description="Seuil de probabilité correspondant à chaque point.",
        examples=[[1.0, 0.409, 0.0]],
    )


class PartitionEvaluation(Schema):
    """Évaluation du modèle sur une partition (validation ou test)."""

    n_cells: int = Field(description="Nombre de cellules évaluées.", examples=[3355])
    n_patients: int = Field(description="Nombre de patients distincts.", examples=[30])
    positive_rate: float = Field(
        description="Part de cellules parasitées dans la partition.", examples=[0.384]
    )
    threshold: float = Field(description="Seuil de décision appliqué.", examples=[0.409])
    metrics: ClassificationMetrics = Field(description="Métriques mesurées.")
    roc_curve: RocCurve = Field(description="Courbe ROC.")


class Evaluation(Schema):
    """Évaluations sur la validation et sur le test."""

    val: PartitionEvaluation = Field(
        description="Validation : sert à choisir le seuil et le champion."
    )
    test: PartitionEvaluation = Field(
        description="Test : patients jamais vus, ne sert qu'à rapporter."
    )


class ImportanceItem(Schema):
    """Importance d'une feature."""

    feature: str = Field(
        description="Nom de la feature (voir `GET /api/v1/features`).", examples=["chrom_a_shift"]
    )
    importance: float = Field(
        description="Importance (plus grand = plus influent).", examples=[0.249]
    )
    signed_value: float | None = Field(
        default=None,
        description="Coefficient signé (régression logistique) : positif = pousse vers "
        "« parasitée ».",
        examples=[1.56],
    )


class ImportanceBlock(Schema):
    """Un type de mesure d'importance, avec les features triées par importance décroissante."""

    kind: str = Field(
        description="`standardized_coefficient` (régression logistique) ou "
        "`impurity_decrease` (arbre, forêt).",
        examples=["impurity_decrease"],
    )
    description: str = Field(description="Mode de calcul, en français.")
    values: list[ImportanceItem] = Field(description="Features triées par importance décroissante.")


class Importances(Schema):
    """Explicabilité : quelles features le modèle utilise."""

    native: ImportanceBlock | None = Field(
        default=None,
        description="Importance propre au modèle (coefficients, impureté de Gini). `null` pour "
        "KNN, SVM-RBF et Gradient Boosting, qui n'en ont pas.",
    )


class TaskInfo(Schema):
    """Ce que le modèle prédit."""

    type: str = Field(description="Type de problème.", examples=["binary_classification"])
    unit: str = Field(
        description="Unité analysée.", examples=["cellule isolée (image d'un seul globule rouge)"]
    )
    labels: dict[str, str] = Field(
        description="Étiquette numérique → nom de classe.",
        examples=[{"0": "Uninfected", "1": "Parasitized"}],
    )
    positive_class: str = Field(
        description="Classe dont on estime la probabilité.", examples=["Parasitized"]
    )


class TrainingDataInfo(Schema):
    """Données utilisées pour entraîner et évaluer le modèle."""

    dataset_id: str = Field(description="Identifiant du dataset.", examples=["nih_malaria"])
    features_sha256: str = Field(
        description="Empreinte SHA-256 du fichier de features : "
        "prouve sur quelles données exactes le modèle a "
        "appris."
    )
    built_at_utc: str = Field(
        description="Date de construction du dataset (UTC, ISO 8601).",
        examples=["2026-11-29T13:32:10+00:00"],
    )
    split_seed: int = Field(description="Graine aléatoire du découpage.", examples=[42])
    group_column: str = Field(
        description="Colonne de regroupement du découpage (jamais coupée entre partitions).",
        examples=["patient_id"],
    )
    n_cells: SplitCounts = Field(description="Nombre de cellules par partition.")
    n_patients: SplitCounts = Field(description="Nombre de patients par partition.")


class Hyperparameters(Schema):
    """Réglages du modèle."""

    search_space: dict[str, list[Any]] = Field(
        description="Valeurs testées pour chaque hyperparamètre (grille).",
        examples=[{"learning_rate": [0.05, 0.1], "max_iter": [200, 400]}],
    )
    fixed: dict[str, Any] = Field(
        description="Réglages fixes, non optimisés.", examples=[{"early_stopping": False}]
    )
    final_only: dict[str, Any] = Field(
        description="Réglages appliqués au seul modèle final (ex. calibration du SVM).",
        examples=[{}],
    )
    selected: dict[str, Any] = Field(
        description="Combinaison retenue par la validation croisée.",
        examples=[{"learning_rate": 0.05, "max_iter": 200}],
    )


class CvCandidate(Schema):
    """Score de validation croisée d'une combinaison d'hyperparamètres."""

    params: dict[str, Any] = Field(description="Combinaison testée.")
    mean: float = Field(description="Score moyen sur les plis.", examples=[0.9898])
    std: float = Field(description="Écart-type entre les plis.", examples=[0.0069])


class CrossValidationSummary(Schema):
    """Résultat de la recherche d'hyperparamètres."""

    method: str = Field(
        description="Méthode de validation croisée.",
        examples=["GroupKFold(5) par patient sur le train"],
    )
    scoring: str = Field(description="Métrique optimisée.", examples=["roc_auc"])
    best_score_mean: float = Field(
        description="Score moyen de la meilleure combinaison.", examples=[0.9898]
    )
    best_score_std: float = Field(
        description="Écart-type de ce score entre les plis.", examples=[0.0069]
    )
    n_candidates: int = Field(description="Nombre de combinaisons testées.", examples=[8])
    search_samples: int = Field(
        description="Nombre de cellules utilisées pour la recherche "
        "(sous-échantillon possible pour KNN et SVM).",
        examples=[19736],
    )
    all_candidates: list[CvCandidate] = Field(
        description="Toutes les combinaisons et leurs "
        "scores : permet de vérifier que la "
        "grille est bien centrée."
    )


class ThresholdInfo(Schema):
    """Seuil de décision du modèle."""

    value: float = Field(
        description="Probabilité au-delà de laquelle une cellule est signalée.", examples=[0.409]
    )
    method: str = Field(description="Méthode de choix.", examples=["youden"])
    fitted_on: str = Field(description="Partition sur laquelle il a été choisi.", examples=["val"])
    description: str = Field(description="Explication en français.")


class ModelSummary(Schema):
    """Une ligne du tableau comparatif des modèles."""

    model_id: str = Field(
        description="Identifiant unique : `<algorithme>-<date UTC>`.",
        examples=["gradient_boosting-20261129_135559"],
    )
    display_name: str = Field(description="Nom lisible.", examples=["Gradient Boosting"])
    algorithm: str = Field(
        description="Classe scikit-learn du classifieur.",
        examples=["HistGradientBoostingClassifier"],
    )
    created_at_utc: str = Field(
        description="Date d'entraînement (UTC, ISO 8601).", examples=["2026-11-29T14:22:38+00:00"]
    )
    feature_version: str = Field(
        description="Version des features utilisée à l'entraînement.", examples=["2.0.0"]
    )
    is_champion: bool = Field(
        description="`true` pour le meilleur ROC-AUC de validation du dernier entraînement."
    )
    is_default: bool = Field(description="Modèle utilisé quand `model_id` n'est pas précisé.")
    compatible: bool = Field(
        description="`false` si le modèle a été entraîné avec une autre "
        "version des features : il ne peut pas être servi."
    )
    threshold: float = Field(description="Seuil de décision.", examples=[0.409])
    val_roc_auc: float = Field(
        description="ROC-AUC de validation (critère de classement).", examples=[0.9923]
    )
    test_metrics: ClassificationMetrics = Field(description="Métriques sur le test.")


class ModelListResponse(Schema):
    """Réponse de `GET /api/v1/models`."""

    current_feature_version: str = Field(
        description="Version des features calculées par ce serveur.", examples=["2.0.0"]
    )
    champion_model_id: str | None = Field(
        description="Champion du dernier entraînement.",
        examples=["gradient_boosting-20261129_135559"],
    )
    default_model_id: str | None = Field(
        description="Modèle servi par défaut (champion, sauf configuration contraire).",
        examples=["gradient_boosting-20261129_135559"],
    )
    models: list[ModelSummary] = Field(
        description="Modèles triés par ROC-AUC de validation décroissant."
    )


class ModelCardResponse(Schema):
    """Model card complète : tout ce qu'il faut savoir pour comprendre et reproduire un modèle."""

    model_id: str = Field(
        description="Identifiant unique.", examples=["gradient_boosting-20261129_135559"]
    )
    run_id: str = Field(
        description="Entraînement qui l'a produit.", examples=["run_20261129_135559"]
    )
    name: str = Field(
        description="Nom technique de la configuration.", examples=["gradient_boosting"]
    )
    display_name: str = Field(description="Nom lisible.", examples=["Gradient Boosting"])
    algorithm: str = Field(
        description="Classe scikit-learn du classifieur.",
        examples=["HistGradientBoostingClassifier"],
    )
    pipeline_steps: list[str] = Field(
        description="Étapes du Pipeline : `scaler` (standardisation) puis `clf` (classifieur).",
        examples=[["clf"]],
    )
    created_at_utc: str = Field(description="Date d'entraînement (UTC).")
    training_seconds: float = Field(
        description="Durée totale d'entraînement et d'évaluation.", examples=[95.9]
    )
    is_champion: bool = Field(description="Champion du dernier entraînement ?")
    compatible: bool = Field(description="Servable avec la version actuelle des features ?")
    task: TaskInfo = Field(description="Tâche apprise : type de problème et classes.")
    feature_version: str = Field(description="Version des features.", examples=["2.0.0"])
    feature_names: list[str] = Field(
        description="Features, dans l'ordre exact attendu par le modèle."
    )
    dataset: TrainingDataInfo = Field(description="Données d'entraînement et d'évaluation.")
    hyperparameters: Hyperparameters = Field(description="Grille testée et réglage retenu.")
    cross_validation: CrossValidationSummary = Field(description="Recherche d'hyperparamètres.")
    threshold: ThresholdInfo = Field(description="Seuil de décision.")
    evaluation: Evaluation = Field(description="Résultats sur validation et test.")
    importances: Importances = Field(description="Importance des features.")
    environment: dict[str, str] = Field(
        description="Versions exactes de Python et des bibliothèques à l'entraînement.",
        examples=[{"python": "3.12.3", "scikit-learn": "1.9.1"}],
    )
    disclaimer: str = Field(description="Avertissement d'usage.")
