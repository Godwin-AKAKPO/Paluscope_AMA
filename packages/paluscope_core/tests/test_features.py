"""Extraction des features : liste stable, valeurs finies, signal biologique."""

import numpy as np

from paluscope_core.features import FEATURE_FAMILIES, extract_features, family_of, feature_names


def test_feature_list_is_stable_and_complete(healthy_cell):
    values = extract_features(healthy_cell).values
    assert tuple(values) == feature_names()  # mêmes noms, même ordre
    assert len(feature_names()) == len(set(feature_names()))  # aucun doublon


def test_every_feature_belongs_to_a_documented_family():
    assert all(family_of(name) in FEATURE_FAMILIES for name in feature_names())


def test_all_values_are_finite(healthy_cell, parasitized_cell):
    for img in (healthy_cell, parasitized_cell):
        result = extract_features(img)
        assert result.n_non_finite == 0
        assert np.isfinite(list(result.values.values())).all()


def test_degenerate_image_never_produces_nan():
    flat = np.full((30, 30, 3), 128, dtype=np.uint8)  # aucune cellule visible
    result = extract_features(flat)
    assert np.isfinite(list(result.values.values())).all()


def test_chromatin_features_separate_the_two_cells(healthy_cell, parasitized_cell):
    h = extract_features(healthy_cell).values
    p = extract_features(parasitized_cell).values
    assert p["chrom_area_ratio"] > h["chrom_area_ratio"]
    assert p["chrom_darkest_z"] > h["chrom_darkest_z"]
    assert p["chrom_b_shift"] < 0  # tache violette : tire vers le bleu (b* négatif)


def test_features_are_deterministic(healthy_cell):
    assert extract_features(healthy_cell).values == extract_features(healthy_cell).values
