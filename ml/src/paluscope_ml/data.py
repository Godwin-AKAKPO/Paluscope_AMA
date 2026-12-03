"""Chargement du dataset construit par build_dataset et découpage en X / y / groupes.

Vocabulaire scikit-learn :
    X       matrice (n_exemples × n_features) des valeurs numériques
    y       vecteur des étiquettes (1 = parasitée, 0 = saine)
    groups  identifiant du patient de chaque exemple (pour la validation croisée groupée)
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

import numpy as np
import pandas as pd

from .common import read_json, resolve_path


@dataclass(frozen=True)
class Partition:
    """Une partition (train, val ou test) prête pour scikit-learn."""

    X: np.ndarray
    y: np.ndarray
    groups: np.ndarray
    image_ids: np.ndarray

    @property
    def n_patients(self) -> int:
        return int(len(np.unique(self.groups)))


@dataclass(frozen=True)
class Dataset:
    """Le dataset complet, découpé, avec ses métadonnées."""

    train: Partition
    val: Partition
    test: Partition
    feature_names: list[str]
    manifest: dict
    features_path: Path


def load_dataset(dataset_dir: str | Path) -> Dataset:
    """Relit features.parquet + manifest.json et renvoie les trois partitions.

    Seules les lignes éligibles (split ∈ {train, val, test}) sont utilisées ;
    les lignes "excluded" (illisibles, rejetées par le QC, doublons) sont ignorées.
    """
    directory = resolve_path(dataset_dir)
    manifest = read_json(directory / "manifest.json")
    features_path = directory / manifest["files"]["features"]
    df = pd.read_parquet(features_path)

    # L'ordre des colonnes est celui enregistré dans le manifest : c'est cet
    # ordre exact que le modèle attendra ensuite (et que l'API reproduira).
    names: list[str] = list(manifest["feature_names"])
    missing = [n for n in names if n not in df.columns]
    if missing:
        raise ValueError(f"Colonnes de features absentes du parquet : {missing[:5]}…")

    def partition(split_name: str) -> Partition:
        part = df[df["split"] == split_name]
        return Partition(
            X=part[names].to_numpy(dtype=np.float64),
            y=part["label"].to_numpy(dtype=np.int64),
            groups=part["patient_id"].to_numpy(dtype=str),
            image_ids=part["image_id"].to_numpy(dtype=str),
        )

    return Dataset(
        train=partition("train"),
        val=partition("val"),
        test=partition("test"),
        feature_names=names,
        manifest=manifest,
        features_path=features_path,
    )
