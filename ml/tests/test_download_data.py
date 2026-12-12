"""Téléchargement des images : testé sans réseau, avec une petite archive locale (file://)."""

from __future__ import annotations

import zipfile
from pathlib import Path

from paluscope_ml import download_data as dd


def _config(tmp_path: Path) -> dict:
    return {
        "classes": [
            {"name": "Parasitized", "dir": str(tmp_path / "raw" / "Parasitized"), "label": 1},
            {"name": "Uninfected", "dir": str(tmp_path / "raw" / "Uninfected"), "label": 0},
        ]
    }


def _fake_archive(tmp_path: Path) -> str:
    """Archive organisée comme celle de la NLM, avec une copie en double plus petite."""
    archive = tmp_path / "cell_images.zip"
    with zipfile.ZipFile(archive, "w") as zf:
        for cls, n in (("Parasitized", 3), ("Uninfected", 2)):
            for i in range(n):
                zf.writestr(f"cell_images/{cls}/c{i}.png", b"png")
            zf.writestr(f"cell_images/{cls}/Thumbs.db", b"x")
            zf.writestr(f"cell_images/cell_images/{cls}/c0.png", b"png")
    return archive.as_uri()


def test_downloads_and_places_images(tmp_path, monkeypatch):
    monkeypatch.setattr(
        dd, "resolve_path", lambda p: Path(p) if Path(p).is_absolute() else tmp_path / p
    )
    counts = dd.ensure_dataset(_config(tmp_path), source="nih", nih_url=_fake_archive(tmp_path))
    assert counts == {"Parasitized": 3, "Uninfected": 2}
    assert (tmp_path / "raw" / "Parasitized" / "c2.png").exists()


def test_skips_when_images_present(tmp_path, monkeypatch):
    monkeypatch.setattr(
        dd, "resolve_path", lambda p: Path(p) if Path(p).is_absolute() else tmp_path / p
    )
    for cls in ("Parasitized", "Uninfected"):
        d = tmp_path / "raw" / cls
        d.mkdir(parents=True)
        (d / "a.png").write_bytes(b"png")
    counts = dd.ensure_dataset(
        _config(tmp_path), source="nih", nih_url="http://invalid.example/none.zip"
    )
    assert counts == {"Parasitized": 1, "Uninfected": 1}


def test_falls_back_to_nih_when_kaggle_fails(tmp_path, monkeypatch):
    monkeypatch.setattr(
        dd, "resolve_path", lambda p: Path(p) if Path(p).is_absolute() else tmp_path / p
    )

    def boom():
        raise ConnectionError("Kaggle indisponible")

    monkeypatch.setattr(dd, "download_from_kaggle", boom)
    counts = dd.ensure_dataset(_config(tmp_path), source="auto", nih_url=_fake_archive(tmp_path))
    assert counts == {"Parasitized": 3, "Uninfected": 2}
