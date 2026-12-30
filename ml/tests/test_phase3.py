"""Phase 3 : mesures, exploration de NIH, puis chaîne « autre laboratoire » complète.

Images synthétiques : on vérifie le CODE, les scores n'ont aucune valeur scientifique.
"""

import numpy as np
import pandas as pd
import pytest
from PIL import Image

from paluscope_core.synthetic import make_cell
from paluscope_ml.common import load_yaml
from paluscope_ml.phase3.annotations import Box, assign_boxes, check_classes, read_csv
from paluscope_ml.phase3.build_external import build_external
from paluscope_ml.phase3.explore import explore
from paluscope_ml.phase3.structure import eta_squared, knee_value, uncertainty_coefficient
from paluscope_ml.phase3.transfer import drift_table, interpret, transfer


# --- Mesures ------------------------------------------------------------------
def test_eta_squared_bounds():
    factor = np.repeat(["a", "b"], 50)
    assert eta_squared(np.repeat([0.0, 1.0], 50), factor) == pytest.approx(1)
    assert eta_squared(np.tile([0.0, 1.0], 50), factor) == pytest.approx(0)


def test_uncertainty_sees_patients_even_with_few_clusters():
    """Le cas où l'ARI trompe : 2 groupes, 40 patients, chaque patient dans UN groupe."""
    patients = np.repeat(np.arange(40), 10)
    assert uncertainty_coefficient(patients % 2, patients) == pytest.approx(1)
    assert uncertainty_coefficient(np.tile([0, 1], 200), patients) == pytest.approx(0)


def test_knee_is_where_the_curve_bends():
    assert knee_value(np.r_[np.linspace(0, 1, 90), np.linspace(1, 20, 11)[1:]]) == pytest.approx(1)


# --- Annotations ----------------------------------------------------------------
HEADER = "Image_name,xmin,ymin,width,height,Class\n"


def test_csv_boxes_are_read_once(tmp_path):
    path = tmp_path / "a.csv"
    path.write_text(HEADER + "a.jpg,40,60,20,80,P\na.jpg,40,60,20,80,P\nb.jpg,5,10,10,20,W\n")
    boxes, duplicates = read_csv(path, {"P": "parasite", "W": "ignore"})
    assert boxes == {
        "a.jpg": [Box("parasite", 40, 60, 60, 140)],
        "b.jpg": [Box("ignore", 5, 10, 15, 30)],
    }
    assert duplicates == 1


@pytest.mark.parametrize(
    "text",
    [
        HEADER + "a.jpg,1,1,5,5,Inconnue",
        HEADER + "a.jpg,1,1,0,5,P",
        HEADER + "a.jpg,-3,1,5,5,P",
        HEADER + "a.jpg,1,1,,5,P",
        "Image_name,xmin,ymin,Class\na.jpg,1,1,P",
    ],
)
def test_unexpected_annotation_is_an_error_not_a_guess(tmp_path, text):
    path = tmp_path / "a.csv"
    path.write_text(text)
    with pytest.raises(ValueError):
        read_csv(path, {"P": "parasite"})


def test_classes_must_be_filled_in():
    with pytest.raises(ValueError, match="external.classes"):
        check_classes(None)


def test_box_goes_to_the_cell_it_covers_most():
    labels = np.zeros((20, 20), dtype=int)
    labels[2:8, 2:8], labels[2:8, 9:15] = 1, 2
    boxes = [Box("parasite", 7, 2, 14, 8), Box("parasite", 16, 16, 19, 19)]
    found, orphans = assign_boxes(labels, boxes)
    assert found == {2: {"parasite"}}
    assert orphans == [boxes[1]]


def test_box_is_not_given_to_a_neighbour():
    """Cellule annotée perdue au découpage : la voisine qui dépasse n'hérite pas du parasite."""
    labels = np.zeros((40, 40), dtype=int)
    labels[5:25, 5:25] = 1
    beside, inside = Box("parasite", 22, 5, 38, 25), Box("parasite", 10, 10, 14, 14)
    assert assign_boxes(labels, [beside]) == ({}, [beside])
    assert assign_boxes(labels, [inside]) == ({1: {"parasite"}}, [])  # parasite seul encadré


# --- Dérive et lecture --------------------------------------------------------------
def test_drift_compares_like_with_like():
    """Même distribution par classe mais proportions différentes : aucune dérive."""
    rng = np.random.default_rng(0)

    def sample(n_healthy, n_sick):
        values = np.r_[rng.normal(0, 1, n_healthy), rng.normal(5, 1, n_sick)]
        return pd.DataFrame({"f": values, "label": np.repeat([0, 1], [n_healthy, n_sick])})

    table = drift_table(sample(3000, 500), sample(500, 3000), ["f"], {"f": 1.0})
    assert table.loc[0, "ks"] < 0.08


def test_interpretation_follows_the_plan():
    nih = {"roc_auc": 0.99, "sensitivity": 0.95, "specificity": 0.97}
    assert "résiste" in interpret(nih, nih)
    assert "seuil" in interpret(nih, {**nih, "sensitivity": 0.6})
    assert "dégrade" in interpret(nih, {**nih, "roc_auc": 0.8})


# --- Chaînes complètes ---------------------------------------------------------------
def test_explore_end_to_end_and_keeps_manual_review(demo, tmp_path):
    config = load_yaml("ml/configs/phase3.yaml")["explore"]
    config.update(
        dataset_dir=str(demo.processed_dir / "nih_malaria"),
        artifacts_dir=str(demo.artifacts_dir),
        output_dir=str(tmp_path),
        kmeans={"k_values": [2, 3], "silhouette_sample": 100},
        hierarchical={"k_values": [2, 3], "min_healthy_cells": 2},
        dbscan={"min_samples": 4, "eps_factors": [1.0]},
    )
    report = explore(config)
    assert report["n_patients"] == demo.manifest["split"]["groups_per_split"]["train"]
    assert report["pca"]["variance_kept"] >= 0.9
    review = tmp_path / "3_atypiques_a_examiner.csv"
    listing = pd.read_csv(review, dtype=str)
    assert len(listing) == report["atypical"]["n_total"] > 0
    listing["type_observe"] = "artefact"
    listing.to_csv(review, index=False)
    explore(config)  # relancer ne doit pas effacer l'examen de l'équipe
    assert (pd.read_csv(review, dtype=str)["type_observe"] == "artefact").all()


@pytest.fixture(scope="module")
def smear_photos(tmp_path_factory):
    """Photos entières synthétiques : 12 cellules sur fond clair, une sur trois parasitée."""
    root = tmp_path_factory.mktemp("frottis")
    rng = np.random.default_rng(1)
    lines = [HEADER.strip()]
    for n in range(4):
        photo = np.full((420, 560, 3), 235, dtype=np.uint8)
        for i in range(12):
            y, x = 25 + (i // 4) * 130, 25 + (i % 4) * 130
            cell = make_cell(i % 3 == 0, rng, size=110)
            seen = cell.sum(axis=2) > 0
            photo[y : y + 110, x : x + 110][seen] = cell[seen]
            if i % 3 == 0:
                lines.append(f"photo{n}.png,{x + 15},{y + 15},80,80,P")
        Image.fromarray(photo).save(root / f"photo{n}.png")
    (root / "labels.csv").write_text("\n".join(lines))
    return root


def test_external_photos_to_transfer_report(demo, smear_photos, tmp_path):
    nih_dir = str(demo.processed_dir / "nih_malaria")
    config = load_yaml("ml/configs/phase3.yaml")
    config["external"].update(
        dataset_id="synthetique", nih_dir=nih_dir, images_dir=str(smear_photos),
        labels_csv=str(smear_photos / "labels.csv"), output_dir=str(tmp_path / "ext"),
        classes={"P": "parasite"}, workers=2,
    )  # fmt: skip
    manifest = build_external(config["external"])
    assert manifest["counts"]["per_class"] == {"Uninfected": 32, "Parasitized": 16}
    assert manifest["counts"]["parasite_cells_lost"] == 0

    config["transfer"].update(
        nih_dir=nih_dir, external_dir=str(tmp_path / "ext"),
        artifacts_dir=str(demo.artifacts_dir), output_dir=str(tmp_path / "out"),
    )  # fmt: skip
    report = transfer(config["transfer"])
    assert set(report["results"]) == {"NIH (test)", "externe", "externe normalisé"}
    m = report["results"]["externe"]
    # Photos sans EXIF : un seul appareil, « non précisé », donc les mêmes scores.
    assert report["results_by_device"]["non précisé"]["tp"] == m["tp"]
    assert m["tp"] + m["fn"] == 16 and m["tn"] + m["fp"] == 32
    # Annotations « complètes ou non : inconnu » → le rapport doit le dire.
    assert any("complètes" in w for w in report["warnings"])
