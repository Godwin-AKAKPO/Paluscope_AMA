"""Métriques : vérification sur des exemples calculables à la main."""

import numpy as np
import pytest

from paluscope_ml.evaluate import all_metrics, threshold_metrics, youden_threshold


def test_confusion_counts_and_rates():
    y = np.array([1, 1, 1, 0, 0, 0, 0])
    scores = np.array([0.9, 0.8, 0.2, 0.7, 0.1, 0.1, 0.3])
    m = threshold_metrics(y, scores, threshold=0.5)
    # Prédits positifs : 0.9, 0.8 (vrais) et 0.7 (faux) ; 0.2 est un positif manqué.
    assert (m["tp"], m["fp"], m["tn"], m["fn"]) == (2, 1, 3, 1)
    assert m["sensitivity"] == pytest.approx(2 / 3)
    assert m["specificity"] == pytest.approx(3 / 4)
    assert m["precision"] == pytest.approx(2 / 3)


def test_perfect_ranking_gives_auc_one():
    y = np.array([0, 0, 1, 1])
    m = all_metrics(y, np.array([0.1, 0.2, 0.8, 0.9]), 0.5)
    assert m["roc_auc"] == 1.0


def test_youden_threshold_separates_perfectly_separable_scores():
    y = np.array([0, 0, 0, 1, 1, 1])
    scores = np.array([0.1, 0.2, 0.3, 0.6, 0.7, 0.8])
    t = youden_threshold(y, scores)
    assert 0.3 < t <= 0.6
    m = threshold_metrics(y, scores, t)
    assert m["sensitivity"] == 1.0 and m["specificity"] == 1.0
