"""Mesures qui répondent à « qu'est-ce qui sépare les cellules ? ».

Deux nombres entre 0 et 1, calculés pour un FACTEUR (la classe ou le patient) :

  eta_squared(valeurs, facteur)       pour un axe continu (PCA)
      η² = variance entre les groupes / variance totale
      0 = le facteur n'explique rien de l'axe ; 1 = il l'explique entièrement.

  uncertainty_coefficient(groupes, facteur)     pour un clustering
      U = I(groupe ; facteur) / H(groupe)
      « connaître le facteur, de combien cela aide-t-il à deviner le groupe ? »
      0 = pas du tout ; 1 = on devine le groupe à coup sûr.

Pourquoi pas l'indice de Rand ajusté (ARI) pour les patients ? Il compare deux
découpages et reste mécaniquement proche de 0 quand on compare 2 groupes à 140
patients, même si chaque patient tombe entièrement dans un seul groupe.

Piège : la classe et le patient sont liés
-----------------------------------------
Un patient sain n'a aucune cellule parasitée. Une part de ce que « le patient
explique » vient donc de la maladie. On mesure aussi l'effet du patient parmi
les seules cellules SAINES : là, la maladie ne peut plus rien expliquer.
"""

from __future__ import annotations

import numpy as np


def _codes(values: np.ndarray) -> np.ndarray:
    return np.unique(np.asarray(values), return_inverse=True)[1]


def eta_squared(values: np.ndarray, factor: np.ndarray) -> float:
    """Part de la variance de `values` expliquée par les groupes de `factor`."""
    x = np.asarray(values, dtype=np.float64)
    codes = _codes(factor)
    total = float(((x - x.mean()) ** 2).sum())
    if total == 0.0:
        return 0.0
    counts = np.bincount(codes)
    means = np.bincount(codes, weights=x) / counts
    return float((counts * (means - x.mean()) ** 2).sum() / total)


def uncertainty_coefficient(clusters: np.ndarray, factor: np.ndarray) -> float:
    """Part de l'entropie de `clusters` levée quand on connaît `factor` (U de Theil)."""
    c, f = _codes(clusters), _codes(factor)
    table = np.zeros((c.max() + 1, f.max() + 1))
    np.add.at(table, (c, f), 1)
    joint = table / table.sum()
    pc, pf = joint.sum(axis=1), joint.sum(axis=0)
    h_cluster = -float((pc[pc > 0] * np.log(pc[pc > 0])).sum())
    if h_cluster == 0.0:
        return 0.0
    nz = joint > 0
    mutual = float((joint[nz] * np.log(joint[nz] / np.outer(pc, pf)[nz])).sum())
    return mutual / h_cluster


def knee_value(sorted_values: np.ndarray) -> float:
    """Valeur au « coude » d'une courbe croissante.

    On trace la droite qui relie le premier et le dernier point ; le coude est le
    point de la courbe le plus éloigné, en dessous, de cette droite.
    """
    y = np.asarray(sorted_values, dtype=np.float64)
    if len(y) < 3 or y[-1] == y[0]:
        return float(y[-1])
    x01 = np.linspace(0, 1, len(y))
    y01 = (y - y[0]) / (y[-1] - y[0])
    return float(y[int(np.argmax(x01 - y01))])
