"""Identifiants patient NIH et découpage par patient sans fuite."""

import numpy as np
import pandas as pd
import pytest

from paluscope_core.registry import parse_nih_filename
from paluscope_core.splitting import find_leaked_groups, grouped_split


@pytest.mark.parametrize(
    ("stem", "patient", "field", "cell"),
    [
        (
            "C100P61ThinF_IMG_20150918_144104_cell_162",
            "C100",
            "C100P61ThinF_IMG_20150918_144104",
            162,
        ),
        (
            "C37BP2_thinF_IMG_20150620_131423a_cell_92",
            "C37",
            "C37BP2_thinF_IMG_20150620_131423a",
            92,
        ),
        ("C1_thinF_IMG_20150604_104722_cell_9", "C1", "C1_thinF_IMG_20150604_104722", 9),
    ],
)
def test_parse_nih_filename(stem, patient, field, cell):
    info = parse_nih_filename(stem)
    assert (info.patient_id, info.field_id, info.cell_index) == (patient, field, cell)


def test_unknown_filename_never_invents_an_identifier():
    info = parse_nih_filename("photo_du_labo")
    assert info.patient_id is None and info.field_id is None and info.cell_index is None


def _cohort(n_infected=30, n_healthy=10, cells=8) -> pd.DataFrame:
    rows = []
    for p in range(n_infected + n_healthy):
        for c in range(cells):
            label = int(p < n_infected and c % 2 == 0)  # patients sains : jamais de positif
            rows.append({"patient_id": f"C{p}", "label": label})
    return pd.DataFrame(rows)


def test_split_has_no_leakage_and_respects_ratios():
    df = _cohort()
    split, report = grouped_split(df, "patient_id", "label", seed=1)
    assert report.leaked_groups == []
    assert find_leaked_groups(df["patient_id"], split) == []
    assert set(split) == {"train", "val", "test"}
    assert report.groups_per_split == {"train": 28, "val": 6, "test": 6}


def test_each_split_receives_healthy_patients():
    df = _cohort()
    split, _ = grouped_split(df, "patient_id", "label", seed=3)
    healthy = df.groupby("patient_id")["label"].max() == 0
    for name in ("train", "val", "test"):
        patients = df.loc[split == name, "patient_id"].unique()
        assert healthy[patients].any(), f"aucun patient sain dans {name}"


def test_split_is_reproducible_with_seed():
    df = _cohort()
    first, _ = grouped_split(df, "patient_id", "label", seed=42)
    second, _ = grouped_split(df, "patient_id", "label", seed=42)
    assert first.equals(second)


def test_missing_group_is_refused():
    df = _cohort()
    df.loc[0, "patient_id"] = np.nan
    with pytest.raises(ValueError, match="sans 'patient_id'"):
        grouped_split(df, "patient_id", "label")


def test_leak_detector_finds_shared_patient():
    groups = pd.Series(["A", "A", "B"])
    split = pd.Series(["train", "test", "train"])
    assert find_leaked_groups(groups, split) == ["A"]
