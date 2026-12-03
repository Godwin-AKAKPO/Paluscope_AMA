"""Métriques d'évaluation de la Phase 2.

Le cahier des charges demande, pour la classification : Precision,
Recall/Sensitivity, Specificity, F1, ROC-AUC et matrice de confusion.

Matrice de confusion (classe positive = parasitée) :

                      prédit parasitée   prédit saine
    vraie parasitée         TP               FN
    vraie saine             FP               TN

    Sensibilité (rappel)  = TP / (TP + FN)   part des cellules parasitées détectées
    Spécificité           = TN / (TN + FP)   part des cellules saines reconnues
    Précision (VPP)       = TP / (TP + FP)   part des alertes qui sont justes
    F1                    = 2·P·R / (P + R)  moyenne harmonique précision/rappel
    Exactitude            = (TP + TN) / N    part des cellules bien classées
    ROC-AUC  probabilité qu'une cellule parasitée tirée au hasard reçoive un
             score plus élevé qu'une cellule saine tirée au hasard. Ne dépend
             pas du seuil : mesure la qualité du CLASSEMENT.
"""

from __future__ import annotations

from typing import Any

import numpy as np
from sklearn.metrics import roc_auc_score, roc_curve


def _safe_div(num: float, den: float) -> float:
    return float(num / den) if den > 0 else 0.0


def threshold_metrics(y: np.ndarray, scores: np.ndarray, threshold: float) -> dict[str, float]:
    """Métriques qui dépendent du seuil (score ≥ seuil ⇒ prédit parasitée)."""
    pred = (scores >= threshold).astype(int)
    tp = int(((pred == 1) & (y == 1)).sum())
    tn = int(((pred == 0) & (y == 0)).sum())
    fp = int(((pred == 1) & (y == 0)).sum())
    fn = int(((pred == 0) & (y == 1)).sum())
    sens = _safe_div(tp, tp + fn)
    spec = _safe_div(tn, tn + fp)
    prec = _safe_div(tp, tp + fp)
    return {
        "tp": tp,
        "fp": fp,
        "tn": tn,
        "fn": fn,
        "accuracy": _safe_div(tp + tn, len(y)),
        "sensitivity": sens,
        "specificity": spec,
        "precision": prec,
        "f1": _safe_div(2 * prec * sens, prec + sens),
    }


def all_metrics(y: np.ndarray, scores: np.ndarray, threshold: float) -> dict[str, float]:
    """Métriques du seuil + ROC-AUC (qualité du classement)."""
    out = threshold_metrics(y, scores, threshold)
    both_classes = len(np.unique(y)) == 2
    out["roc_auc"] = float(roc_auc_score(y, scores)) if both_classes else float("nan")
    return out


def youden_threshold(y: np.ndarray, scores: np.ndarray) -> float:
    """Seuil maximisant l'indice de Youden J = sensibilité + spécificité − 1.

    Graphiquement : le point de la courbe ROC le plus éloigné de la diagonale.
    À calculer sur la VALIDATION, puis à appliquer tel quel au test.
    """
    fpr, tpr, thresholds = roc_curve(y, scores)
    best = int(np.argmax(tpr - fpr))
    # roc_curve peut renvoyer +∞ comme premier seuil : on le borne à 1.
    return float(min(thresholds[best], 1.0))


def roc_points(y: np.ndarray, scores: np.ndarray, max_points: int = 101) -> dict[str, list]:
    """Points de la courbe ROC, sous-échantillonnés (pour l'affichage via l'API)."""
    fpr, tpr, thr = roc_curve(y, scores)
    if len(fpr) > max_points:
        idx = np.unique(np.linspace(0, len(fpr) - 1, max_points).round().astype(int))
        fpr, tpr, thr = fpr[idx], tpr[idx], thr[idx]
    thr = np.minimum(thr, 1.0)
    return {
        "fpr": fpr.round(5).tolist(),
        "tpr": tpr.round(5).tolist(),
        "thresholds": thr.round(5).tolist(),
    }


def evaluate_partition(
    y: np.ndarray, scores: np.ndarray, groups: np.ndarray, threshold: float
) -> dict[str, Any]:
    """Évaluation complète d'une partition, au format enregistré dans la model card."""
    if len(np.unique(y)) < 2:
        # ROC-AUC indéfini (NaN, invalide en JSON). Le split stratifié l'empêche ;
        # si cela arrive, c'est que les données ou la configuration sont anormales.
        raise ValueError(
            "La partition évaluée ne contient qu'une seule classe : "
            "vérifier le dataset et les ratios du split."
        )
    return {
        "n_cells": int(len(y)),
        "n_patients": int(len(np.unique(groups))),
        "positive_rate": float(y.mean()),
        "threshold": float(threshold),
        "metrics": all_metrics(y, scores, threshold),
        "roc_curve": roc_points(y, scores),
    }
