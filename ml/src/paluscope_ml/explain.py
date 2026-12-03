"""Explicabilité : quelles features le modèle utilise-t-il ?

Importance NATIVE, propre à chaque type de modèle :
  - Régression logistique : coefficient w de chaque feature standardisée.
    |w| = force de l'influence ; signe + ⇒ pousse vers "parasitée".
  - Arbre / forêt : diminution moyenne de l'impureté de Gini apportée par
    les coupures sur cette feature (somme normalisée à 1).
  - KNN, SVM-RBF, HistGradientBoosting : pas d'importance native (None).
"""

from __future__ import annotations

import numpy as np
from sklearn.pipeline import Pipeline


def native_importances(model: Pipeline, feature_names: list[str]) -> dict | None:
    """Importance native, triée par ordre décroissant, ou None si indisponible."""
    clf = model.named_steps["clf"]
    if hasattr(clf, "coef_"):
        coefs = clf.coef_[0]
        order = np.argsort(-np.abs(coefs))
        return {
            "kind": "standardized_coefficient",
            "description": "Coefficient de la régression logistique sur features standardisées "
            "(signe + : pousse vers 'parasitée').",
            "values": [
                {
                    "feature": feature_names[i],
                    "importance": float(abs(coefs[i])),
                    "signed_value": float(coefs[i]),
                }
                for i in order
            ],
        }
    if hasattr(clf, "feature_importances_"):
        imp = clf.feature_importances_
        order = np.argsort(-imp)
        return {
            "kind": "impurity_decrease",
            "description": "Diminution moyenne de l'impureté de Gini (somme = 1).",
            "values": [{"feature": feature_names[i], "importance": float(imp[i])} for i in order],
        }
    return None
