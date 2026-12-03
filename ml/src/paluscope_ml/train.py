"""Entraînement, évaluation et sélection des 6 classifieurs.

Commande :
    uv run paluscope-train                    (configuration ml/configs/training.yaml)
    uv run paluscope-train --only svm knn     (seulement certains modèles)

Protocole, pour CHAQUE modèle :

  1. Recherche d'hyperparamètres (GridSearchCV) sur le TRAIN, par validation
     croisée GROUPÉE : GroupKFold découpe les patients du train en 5 paquets ;
     on entraîne sur 4 paquets et on mesure le ROC-AUC sur le 5ᵉ, cinq fois.
     Chaque combinaison d'hyperparamètres reçoit ainsi un score moyen mesuré
     sur des patients jamais vus.
  2. Ré-entraînement du meilleur réglage sur TOUT le train.
  3. Choix du seuil de décision sur la VALIDATION (indice de Youden).
  4. Évaluation sur la validation, puis sur le TEST.
  5. Sauvegarde du modèle + model card.

Puis, entre les modèles : le CHAMPION est celui qui a le meilleur ROC-AUC sur
la VALIDATION. Le test n'intervient dans AUCUNE décision : il ne sert qu'à
rapporter une performance non biaisée à la fin.
"""

from __future__ import annotations

import argparse
import time
from datetime import datetime
from typing import Any

import numpy as np
from sklearn.model_selection import GridSearchCV, GroupKFold

from paluscope_core.io import sha256_file

from .common import environment_versions, load_yaml, utc_now_iso, utc_stamp, write_json
from .data import Dataset, load_dataset
from .evaluate import evaluate_partition, youden_threshold
from .explain import native_importances
from .model_store import save_model, set_champion
from .models import (
    ModelSpec,
    build_pipeline,
    grid_for_pipeline,
    load_model_spec,
    predict_scores,
    strip_prefix,
)

DEFAULT_CONFIG = "ml/configs/training.yaml"


def log(message: str) -> None:
    """Affiche un message horodaté, immédiatement (flush=True : pas de mise en mémoire).

    Ainsi on suit l'avancement en direct, même quand la sortie va dans un fichier.
    """
    print(f"[{datetime.now():%H:%M:%S}] {message}", flush=True)


DISCLAIMER = (
    "Prototype de recherche et de formation. Ne délivre aucun diagnostic clinique, "
    "ne prescrit aucun traitement et n'est pas un dispositif médical validé."
)


def search_hyperparameters(spec: ModelSpec, ds: Dataset, cfg: dict) -> dict[str, Any]:
    """Étape 1 : GridSearchCV groupé par patient. Renvoie le meilleur réglage et ses scores."""
    X, y, groups = ds.train.X, ds.train.y, ds.train.groups

    # Sous-échantillonnage optionnel (KNN, SVM : coût en O(n²) ou plus).
    if spec.search_max_samples and len(y) > spec.search_max_samples:
        rng = np.random.default_rng(cfg["seed"])
        idx = np.sort(rng.choice(len(y), size=spec.search_max_samples, replace=False))
        X, y, groups = X[idx], y[idx], groups[idx]

    cv_cfg = cfg["cross_validation"]
    n_candidates = int(np.prod([len(v) for v in spec.param_grid.values()]))
    log(
        f"  1/4 recherche d'hyperparamètres : {n_candidates} réglages × {cv_cfg['n_splits']} plis "
        f"= {n_candidates * cv_cfg['n_splits']} entraînements sur {len(y)} cellules"
    )
    search = GridSearchCV(
        estimator=build_pipeline(spec, seed=cfg["seed"]),
        param_grid=grid_for_pipeline(spec),
        scoring=cv_cfg["scoring"],
        cv=GroupKFold(n_splits=cv_cfg["n_splits"]),
        n_jobs=cfg["n_jobs"],
        refit=False,  # on ré-entraîne nous-mêmes sur tout le train (étape 2)
        error_score="raise",  # une erreur doit arrêter le script, pas être masquée
        # verbose=2 : scikit-learn affiche une ligne par entraînement terminé
        # ("[CV] END clf__C=0.1; score=0.987 total time=2.1s") → progression visible.
        verbose=cfg.get("verbose", 2),
    )
    search.fit(X, y, groups=groups)  # `groups` : c'est ce qui rend la CV "par patient"

    res = search.cv_results_
    best = int(np.flatnonzero(res["rank_test_score"] == 1)[0])
    return {
        "best_params": strip_prefix(res["params"][best]),
        "best_score_mean": float(res["mean_test_score"][best]),
        "best_score_std": float(res["std_test_score"][best]),
        "n_candidates": int(len(res["params"])),
        "search_samples": int(len(y)),
        # Tableau complet : utile pour voir si la grille est bien centrée.
        "all_candidates": [
            {"params": strip_prefix(p), "mean": float(m), "std": float(s)}
            for p, m, s in zip(
                res["params"], res["mean_test_score"], res["std_test_score"], strict=True
            )
        ],
    }


def train_one(spec: ModelSpec, ds: Dataset, cfg: dict, run_id: str, stamp: str) -> dict:
    """Entraîne, évalue et sauvegarde UN modèle. Renvoie sa model card."""
    log(f"=== {spec.display_name} ===")
    started = time.perf_counter()

    search = search_hyperparameters(spec, ds, cfg)
    log(
        f"  meilleurs hyperparamètres : {search['best_params']} "
        f"(ROC-AUC CV = {search['best_score_mean']:.4f} ± {search['best_score_std']:.4f})"
    )

    log(f"  2/4 entraînement final sur tout le train ({len(ds.train.y)} cellules)")
    model = build_pipeline(spec, search["best_params"], final=True, seed=cfg["seed"])
    model.fit(ds.train.X, ds.train.y)

    log("  3/4 seuil sur la validation, puis évaluation sur le test")
    val_scores = predict_scores(model, ds.val.X)
    threshold = youden_threshold(ds.val.y, val_scores)
    evaluation = {
        "val": evaluate_partition(ds.val.y, val_scores, ds.val.groups, threshold),
        "test": evaluate_partition(
            ds.test.y, predict_scores(model, ds.test.X), ds.test.groups, threshold
        ),
    }
    elapsed = round(time.perf_counter() - started, 1)
    t = evaluation["test"]["metrics"]
    log(
        f"  4/4 sauvegarde | seuil (Youden, val) = {threshold:.3f} | "
        f"TEST : ROC-AUC {t['roc_auc']:.4f}, "
        f"sensibilité {t['sensitivity']:.3f}, spécificité {t['specificity']:.3f} "
        f"({elapsed} s)"
    )

    model_id = f"{spec.name}-{stamp}"
    manifest = ds.manifest
    card = {
        "model_id": model_id,
        "run_id": run_id,
        "name": spec.name,
        "display_name": spec.display_name,
        "algorithm": type(model.named_steps["clf"]).__name__,
        "pipeline_steps": [name for name, _ in model.steps],
        "created_at_utc": utc_now_iso(),
        "training_seconds": elapsed,
        "task": {
            "type": "binary_classification",
            "unit": "cellule isolée (image d'un seul globule rouge)",
            "labels": {"0": "Uninfected", "1": "Parasitized"},
            "positive_class": "Parasitized",
        },
        "feature_version": manifest["feature_version"],
        "feature_names": ds.feature_names,
        "dataset": {
            "dataset_id": manifest["dataset_id"],
            "features_sha256": sha256_file(ds.features_path),
            "built_at_utc": manifest["created_at_utc"],
            "split_seed": manifest["split"]["seed"],
            "group_column": manifest["split"]["group_column"],
            "n_cells": {"train": len(ds.train.y), "val": len(ds.val.y), "test": len(ds.test.y)},
            "n_patients": {
                "train": ds.train.n_patients,
                "val": ds.val.n_patients,
                "test": ds.test.n_patients,
            },
        },
        "hyperparameters": {
            "search_space": spec.param_grid,
            "fixed": spec.fixed_params,
            "final_only": spec.final_params,
            "selected": search["best_params"],
        },
        "cross_validation": {
            "method": f"GroupKFold({cfg['cross_validation']['n_splits']}) par patient sur le train",
            "scoring": cfg["cross_validation"]["scoring"],
            **{k: v for k, v in search.items() if k != "best_params"},
        },
        "threshold": {
            "value": threshold,
            "method": "youden",
            "fitted_on": "val",
            "description": "Seuil maximisant sensibilité + spécificité − 1 sur la validation.",
        },
        "evaluation": evaluation,
        "importances": {"native": native_importances(model, ds.feature_names)},
        "config_file": spec.source_file,
        "environment": environment_versions(),
        "disclaimer": DISCLAIMER,
    }
    save_model(cfg["artifacts_dir"], model_id, model, card)
    return {"card": card, "model": model}


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(description="Entraîne les classifieurs PaluScope.")
    parser.add_argument("--config", default=DEFAULT_CONFIG)
    parser.add_argument(
        "--only",
        nargs="*",
        default=None,
        help="noms des modèles à entraîner (ex. logistic_regression svm)",
    )
    args = parser.parse_args(argv)

    cfg = load_yaml(args.config)
    stamp = utc_stamp()
    run_id = f"run_{stamp}"
    ds = load_dataset(cfg["dataset_dir"])
    log(
        f"{run_id} | features v{ds.manifest['feature_version']} "
        f"({len(ds.feature_names)}) | cellules train/val/test = "
        f"{len(ds.train.y)}/{len(ds.val.y)}/{len(ds.test.y)} | patients = "
        f"{ds.train.n_patients}/{ds.val.n_patients}/{ds.test.n_patients}"
    )

    specs = [load_model_spec(p) for p in cfg["models"]]
    if args.only:
        specs = [s for s in specs if s.name in args.only]
        if not specs:
            raise SystemExit(f"Aucun modèle ne correspond à --only {args.only}")

    results = [train_one(spec, ds, cfg, run_id, stamp) for spec in specs]

    # --- Choix du champion (sur la VALIDATION uniquement) ------------------
    metric = cfg["champion_metric"]
    champion = max(results, key=lambda r: r["card"]["evaluation"]["val"]["metrics"][metric])
    champ_card = champion["card"]

    reason = (
        f"Meilleur {metric} sur la validation "
        f"({champ_card['evaluation']['val']['metrics'][metric]:.4f})."
    )
    set_champion(cfg["artifacts_dir"], champ_card["model_id"], reason, run_id)

    # --- Résumé du run -------------------------------------------------------
    leaderboard = sorted(
        (
            {
                "model_id": r["card"]["model_id"],
                "display_name": r["card"]["display_name"],
                "val_roc_auc": r["card"]["evaluation"]["val"]["metrics"]["roc_auc"],
                "test": r["card"]["evaluation"]["test"]["metrics"],
                "training_seconds": r["card"]["training_seconds"],
            }
            for r in results
        ),
        key=lambda row: -row["val_roc_auc"],
    )
    write_json(
        f"{cfg['artifacts_dir']}/runs/{run_id}.json",
        {
            "run_id": run_id,
            "created_at_utc": utc_now_iso(),
            "config": cfg,
            "champion": {"model_id": champ_card["model_id"], "reason": reason},
            "leaderboard": leaderboard,
        },
    )

    print("\n[train] Classement (choisi sur la validation, rapporté sur le test) :")
    print(f"  {'modèle':<26}{'AUC val':>9}{'AUC test':>10}{'Sens.':>8}{'Spéc.':>8}{'F1':>8}")
    for row in leaderboard:
        t = row["test"]
        print(
            f"  {row['display_name']:<26}{row['val_roc_auc']:>9.4f}{t['roc_auc']:>10.4f}"
            f"{t['sensitivity']:>8.3f}{t['specificity']:>8.3f}{t['f1']:>8.3f}"
        )
    print(f"\n[train] Champion : {champ_card['model_id']} — {reason}")


if __name__ == "__main__":
    main()
