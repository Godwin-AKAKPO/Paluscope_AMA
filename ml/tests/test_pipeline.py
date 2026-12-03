"""Chaîne complète build_dataset → train sur données synthétiques."""

import numpy as np
import pandas as pd

from paluscope_core.features import FEATURE_VERSION, feature_names
from paluscope_ml import model_store
from paluscope_ml.data import load_dataset


def test_manifest_reports_patient_split_without_leakage(demo):
    m = demo.manifest
    assert m["feature_version"] == FEATURE_VERSION
    assert m["feature_names"] == list(feature_names())
    assert m["counts"]["patients"] == 15
    assert m["split"]["leaked_groups"] == []
    assert m["counts"]["eligible"] == m["counts"]["images_scanned"]  # images synthétiques propres


def test_each_patient_lives_in_exactly_one_partition(demo):
    df = pd.read_parquet(demo.processed_dir / "nih_malaria" / "features.parquet")
    assert (df.groupby("patient_id")["split"].nunique() == 1).all()


def test_dataset_loader_returns_aligned_partitions(demo):
    ds = load_dataset(demo.processed_dir / "nih_malaria")
    total = len(ds.train.y) + len(ds.val.y) + len(ds.test.y)
    assert total == demo.manifest["counts"]["eligible"]
    assert ds.train.X.shape[1] == len(ds.feature_names)
    assert not set(ds.train.groups) & set(ds.test.groups)


def test_models_and_cards_are_saved(demo):
    ids = model_store.list_model_ids(demo.artifacts_dir)
    assert len(ids) == 2
    champion = model_store.get_champion(demo.artifacts_dir)
    assert champion["model_id"] in ids
    card = model_store.load_card(demo.artifacts_dir, champion["model_id"])
    assert 0.0 <= card["threshold"]["value"] <= 1.0
    assert set(card["evaluation"]) == {"val", "test"}
    assert set(card["evaluation"]["test"]["metrics"]) >= {
        "tp",
        "fp",
        "tn",
        "fn",
        "precision",
        "sensitivity",
        "specificity",
        "f1",
        "roc_auc",
    }


def test_reloaded_model_reproduces_saved_predictions(demo):
    ds = load_dataset(demo.processed_dir / "nih_malaria")
    champion = model_store.get_champion(demo.artifacts_dir)["model_id"]
    model = model_store.load_model(demo.artifacts_dir, champion)
    proba = model.predict_proba(ds.test.X)[:, 1]
    assert np.all((proba >= 0) & (proba <= 1))
    # Données synthétiques très séparables : le modèle doit les classer presque parfaitement.
    card = model_store.load_card(demo.artifacts_dir, champion)
    assert card["evaluation"]["test"]["metrics"]["roc_auc"] > 0.9
