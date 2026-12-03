"""Découpage train / validation / test SANS fuite de patients.

Pourquoi ne pas mélanger les cellules au hasard ?
-------------------------------------------------
Les cellules d'un même patient se ressemblent (même lame, même coloration,
même photo). Si certaines sont en train et d'autres en test, le modèle est
évalué sur des cellules "presque déjà vues" : le score est gonflé et ne dit
rien de son comportement sur un NOUVEAU patient. C'est une fuite de données.
On découpe donc par PATIENT : toutes les cellules d'un patient vont dans la
même partition.

Stratification par type de patient
----------------------------------
Dans NIH, 50 patients sains n'ont QUE des cellules saines. Si le hasard les
plaçait tous en train, le test ne contiendrait aucun patient sain. On sépare
donc les patients en deux "strates" (avec au moins une cellule parasitée /
sans aucune), puis on répartit chaque strate selon les mêmes proportions.
Chaque partition reçoit ainsi les deux types de patients.
"""

from __future__ import annotations

from dataclasses import asdict, dataclass

import numpy as np
import pandas as pd

SPLITS = ("train", "val", "test")


@dataclass(frozen=True)
class SplitReport:
    """Résumé du découpage, enregistré dans le manifest du dataset."""

    group_column: str
    seed: int
    ratios: dict[str, float]
    groups_per_split: dict[str, int]
    rows_per_split: dict[str, int]
    positive_rate_per_split: dict[str, float]  # proportion de cellules parasitées
    leaked_groups: list[str]  # doit TOUJOURS être vide

    def to_dict(self) -> dict:
        return asdict(self)


def _allocate(groups: np.ndarray, ratios: dict[str, float], rng: np.random.Generator) -> dict:
    """Mélange des groupes puis découpe selon les ratios (arrondi au plus proche)."""
    shuffled = rng.permutation(groups)
    n = len(shuffled)
    n_val = int(round(ratios["val"] * n))
    n_test = int(round(ratios["test"] * n))
    n_train = n - n_val - n_test
    return {
        **dict.fromkeys(shuffled[:n_train], "train"),
        **dict.fromkeys(shuffled[n_train : n_train + n_val], "val"),
        **dict.fromkeys(shuffled[n_train + n_val :], "test"),
    }


def grouped_split(
    df: pd.DataFrame,
    group_col: str,
    label_col: str,
    ratios: dict[str, float] | None = None,
    seed: int = 42,
) -> tuple[pd.Series, SplitReport]:
    """Affecte chaque ligne de `df` à "train", "val" ou "test", groupe par groupe.

    Paramètres
    ----------
    df        : une ligne par image (cellule).
    group_col : colonne d'identifiant du groupe à ne jamais couper (ex. patient_id).
    label_col : colonne cible binaire (1 = parasitée) servant à la stratification.
    ratios    : proportions de GROUPES par partition (somme = 1).
    seed      : graine du générateur aléatoire ⇒ découpage reproductible.

    Renvoie
    -------
    (série "split" alignée sur df.index, rapport)
    """
    ratios = ratios or {"train": 0.70, "val": 0.15, "test": 0.15}
    if set(ratios) != set(SPLITS) or not np.isclose(sum(ratios.values()), 1.0):
        raise ValueError(f"Les ratios doivent couvrir {SPLITS} et sommer à 1 : {ratios}")
    if df[group_col].isna().any():
        raise ValueError(
            f"{int(df[group_col].isna().sum())} lignes sans '{group_col}' : impossible de "
            "garantir l'absence de fuite. Les exclure ou documenter leur groupe."
        )

    rng = np.random.default_rng(seed)
    # Strate d'un groupe = 1 s'il contient au moins un exemple positif.
    has_positive = df.groupby(group_col)[label_col].max()
    assignment: dict = {}
    for stratum in sorted(has_positive.unique()):
        groups = np.sort(has_positive.index[has_positive == stratum].to_numpy())
        assignment.update(_allocate(groups, ratios, rng))

    split = df[group_col].map(assignment).rename("split")
    leaked = find_leaked_groups(df[group_col], split)

    report = SplitReport(
        group_column=group_col,
        seed=seed,
        ratios=dict(ratios),
        groups_per_split={s: int(df.loc[split == s, group_col].nunique()) for s in SPLITS},
        rows_per_split={s: int((split == s).sum()) for s in SPLITS},
        positive_rate_per_split={
            s: float(df.loc[split == s, label_col].mean()) if (split == s).any() else 0.0
            for s in SPLITS
        },
        leaked_groups=leaked,
    )
    return split, report


def find_leaked_groups(groups: pd.Series, split: pd.Series) -> list[str]:
    """Liste des groupes présents dans plus d'une partition (fuite). Vide = correct."""
    n_splits = pd.DataFrame({"g": groups, "s": split}).groupby("g")["s"].nunique()
    return sorted(str(g) for g in n_splits.index[n_splits > 1])
