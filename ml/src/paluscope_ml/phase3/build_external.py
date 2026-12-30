"""Points 4, 5 et 8 (préparation) : photos d'un autre laboratoire → tableau au format NIH.

Commande :
    uv run paluscope-phase3-external [--limit 20]        (ou : make phase3-external)

Produit dans data/processed/<jeu>/ :
    features.parquet           une ligne par cellule, mêmes 78 colonnes que NIH
    features_reinhard.parquet  les MÊMES cellules, couleurs normalisées (point 8)
    manifest.json              provenance, comptes, rejets, échelle
    controle_decoupage.png     photos avec contours : À VÉRIFIER À L'ŒIL avant de continuer

Le découpage est fait une seule fois, sur la photo d'origine : entre les deux
tableaux, seule la couleur change.
"""

from __future__ import annotations

import argparse
import multiprocessing
import os
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
from typing import Any

import cv2
import numpy as np
import pandas as pd
from scipy import ndimage as ndi

from paluscope_core.features import FEATURE_VERSION, extract_features, feature_names
from paluscope_core.fields import crop_cell, segment_field
from paluscope_core.io import SUPPORTED_EXTENSIONS, ImageLoadError, load_image_rgb
from paluscope_core.quality import assess_quality
from paluscope_core.segmentation import segment_cell
from paluscope_core.stain import StainStats, reinhard, stain_stats

from ..common import (
    environment_versions,
    load_yaml,
    read_json,
    resolve_path,
    utc_now_iso,
    write_json,
)
from . import figures
from .annotations import Box, assign_boxes, check_classes, read_csv

DEFAULT_CONFIG = "ml/configs/phase3.yaml"
KINDS = {"raw": "features.parquet", "reinhard": "features_reinhard.parquet"}


def nih_reference(nih_dir: str | Path) -> dict[str, Any]:
    """Échelle et couleur de référence, tirées de l'ENTRAÎNEMENT NIH (cellules saines).

    Couleur : NIH mélange deux familles de lames (rose et gris-violet). Leur
    moyenne serait une couleur qui n'existe sur aucune lame. On prend donc un
    patient réel, le plus central (somme des distances aux autres minimale).
    """
    directory = resolve_path(nih_dir)
    df = pd.read_parquet(directory / read_json(directory / "manifest.json")["files"]["features"])
    healthy = df[(df["split"] == "train") & (df["label"] == 0)]
    columns = ["color_lab_l_mean", "color_lab_a_mean", "color_lab_b_mean"]
    sizes = healthy.groupby("patient_id").size()
    eligible = sizes[sizes >= min(20, sizes.max())].index
    means = healthy[healthy["patient_id"].isin(eligible)].groupby("patient_id")[columns].mean()
    points = means.to_numpy()
    total = np.linalg.norm(points[:, None] - points[None], axis=2).sum(axis=1)
    patient = str(means.index[int(np.argmin(total))])
    pixels, numbers = [], []
    for path in healthy.loc[healthy["patient_id"] == patient, "filepath"].head(60):
        rgb = load_image_rgb(Path(path).read_bytes())
        pixels.append(rgb[segment_cell(rgb).mask])
        numbers.append(np.full(len(pixels[-1]), len(pixels)))
    strip = np.concatenate(pixels)[None]  # toutes les cellules mises bout à bout
    return {
        "diameter": float(healthy["geom_equivalent_diameter"].median()),
        "patient_id": patient,
        "stain": stain_stats(strip, np.concatenate(numbers)[None]),
    }


def process_field(task: tuple) -> dict[str, Any]:
    """Traite UNE photo : cellules, étiquettes et features (avec et sans normalisation)."""
    path, boxes, diameter, stain, rim, min_cells = task
    base = {"field_id": Path(path).stem, "raw": [], "reinhard": [], "rejected": {}}
    try:
        rgb = load_image_rgb(Path(path).read_bytes())
    except (OSError, ImageLoadError) as exc:
        return {**base, "skipped": f"illisible : {exc}"}
    height, width = rgb.shape[:2]
    # 5 pixels de marge : un rectangle tracé à la main peut déborder un peu du bord.
    if any(b.x1 > width + 5 or b.y1 > height + 5 for b in boxes):
        raise ValueError(f"{path} : rectangle hors de la photo ({width}×{height})")
    seg = segment_field(rgb)
    base["n_parasites"] = sum(b.role == "parasite" for b in boxes)
    if len(seg.kept) < min_cells:
        return {**base, "skipped": "trop peu de cellules exploitables"}
    roles, orphans = assign_boxes(seg.labels, boxes)
    kept = set(seg.kept)
    # Parasites annotés que le modèle ne verra jamais : perdus par NOTRE découpage.
    lost = sum(b.role == "parasite" for b in orphans)
    lost += sum("parasite" in r for cell, r in roles.items() if cell not in kept)
    base["parasite_cells"] = sum("parasite" in r for r in roles.values()) + sum(
        b.role == "parasite" for b in orphans
    )
    kept_labels = np.where(np.isin(seg.labels, seg.kept), seg.labels, 0)
    normalized = reinhard(rgb, stain_stats(rgb, kept_labels), stain)
    scale = diameter / seg.median_diameter
    ignored = 0
    boxes_by_cell = ndi.find_objects(seg.labels)
    for cell in seg.kept:
        role = roles.get(cell, set())
        if "ignore" in role and "parasite" not in role:
            ignored += 1
            continue
        label = int("parasite" in role)
        rows, cols = box = boxes_by_cell[cell - 1]
        common = {
            "image_id": f"{Path(path).stem}_cell_{cell}",
            "filepath": str(path),
            "field_id": Path(path).stem,
            "cell_index": cell,
            "label": label,
            "label_name": "Parasitized" if label else "Uninfected",
            "artifact": "artifact" in role,
            "x0": cols.start,
            "y0": rows.start,
            "x1": cols.stop,
            "y1": rows.stop,
        }
        for kind, photo in (("raw", rgb), ("reinhard", normalized)):
            crop = crop_cell(photo, seg.labels, cell, scale=scale, rim=rim, box=box)
            extraction = extract_features(crop)
            quality = assess_quality(crop, seg=extraction.segmentation)
            base[kind].append({**common, "qc_status": quality.status.value, **extraction.values})
    return {
        **base,
        "lost_parasites": lost,
        "ignored": ignored,
        "scale": scale,
        "rejected": seg.rejection_counts,
    }


def pair_boxes(
    images_dir: Path, boxes: dict[str, list[Box]]
) -> tuple[list[tuple[Path, list[Box]]], list[str]]:
    """Associe chaque photo à ses rectangles ; renvoie aussi les photos sans annotation."""
    images = sorted(p for p in images_dir.rglob("*") if p.suffix.lower() in SUPPORTED_EXTENSIONS)
    pairs = [(p, boxes[p.name]) for p in images if p.name in boxes]
    return pairs, [p.name for p in images if p.name not in boxes]


def build_external(
    config: dict[str, Any], registry: dict | None = None, limit: int | None = None
) -> dict[str, Any]:
    classes = check_classes(config["classes"])
    images_dir, labels_csv = resolve_path(config["images_dir"]), resolve_path(config["labels_csv"])
    for path in (images_dir, labels_csv):
        if not path.exists():
            raise FileNotFoundError(f"Introuvable : {path}. Voir data/README.md.")
    boxes, duplicates = read_csv(labels_csv, classes)
    pairs, unlabeled = pair_boxes(images_dir, boxes)
    if not pairs:
        raise FileNotFoundError(f"Aucune photo de {images_dir} n'est citée dans {labels_csv}")
    if limit:  # tirage au hasard : les premières photos viennent souvent d'une même lame
        order = np.random.default_rng(0).permutation(len(pairs))[:limit]
        pairs = [pairs[i] for i in sorted(order)]
    reference = nih_reference(config["nih_dir"])
    stain: StainStats = reference["stain"]
    tasks = [
        (str(path), found, reference["diameter"], stain, float(config["rim"]),
         int(config["min_field_cells"]))
        for path, found in pairs
    ]  # fmt: skip
    workers = config.get("workers") or os.cpu_count() or 1
    print(f"[phase 3] {len(tasks)} photos à découper avec {workers} processus…")
    if workers == 1:
        results = [process_field(t) for t in tasks]
    else:
        # « spawn » : processus neufs. Dupliquer (fork) un processus où OpenCV a déjà
        # calculé bloque les enfants indéfiniment.
        with ProcessPoolExecutor(
            max_workers=workers,
            mp_context=multiprocessing.get_context("spawn"),
            initializer=cv2.setNumThreads,
            initargs=(1,),
        ) as pool:
            results = list(pool.map(process_field, tasks, chunksize=4))

    out = resolve_path(config["output_dir"])
    out.mkdir(parents=True, exist_ok=True)
    tables = {kind: pd.DataFrame([r for res in results for r in res[kind]]) for kind in KINDS}
    if tables["raw"].empty:
        raise RuntimeError("Aucune cellule exploitable : vérifier qu'il s'agit de frottis minces.")
    for kind, name in KINDS.items():
        tables[kind].to_parquet(out / name, index=False)

    used = [r for r in results if "skipped" not in r]
    rejected: Counter = Counter()
    for r in used:
        rejected.update(r["rejected"])
    parasite_cells = sum(r["parasite_cells"] for r in used)
    lost = sum(r["lost_parasites"] for r in used)
    manifest = {
        "dataset_id": config["dataset_id"],
        "created_at_utc": utc_now_iso(),
        "registry": registry or {},
        "feature_version": FEATURE_VERSION,
        "feature_names": list(feature_names()),
        "files": KINDS,
        "counts": {
            "fields": len(tasks),
            "fields_used": len(used),
            "fields_skipped": dict(Counter(r["skipped"] for r in results if "skipped" in r)),
            "fields_without_annotation": len(unlabeled),
            "duplicate_annotations_removed": duplicates,
            "cells": len(tables["raw"]),
            "per_class": tables["raw"]["label_name"].value_counts().to_dict(),
            "rejected_cells": dict(rejected),
            "ignored_cells": sum(r["ignored"] for r in used),
            "parasite_cells_annotated": parasite_cells,
            "parasite_cells_lost": lost,
        },
        "exhaustive_annotations": config["exhaustive_annotations"],
        "scale": {
            "nih_median_diameter": reference["diameter"],
            "factors": pd.Series([r["scale"] for r in used]).describe().to_dict(),
        },
        "stain_reference": {"patient_id": reference["patient_id"], **stain.to_dict()},
        "config": config,
        "environment": environment_versions(),
    }
    write_json(out / "manifest.json", manifest)
    ids = {r["field_id"] for r in used}
    shown = [p for p, _ in pairs if p.stem in ids][:6]
    figures.segmentation_check(shown, tables["raw"], out / "controle_decoupage.png")
    print(f"[phase 3] {manifest['counts']}")
    print(f"[phase 3] VÉRIFIER À L'ŒIL : {out / 'controle_decoupage.png'}")
    return manifest


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(description="Phase 3 : photos de frottis → tableau NIH.")
    parser.add_argument("--config", default=DEFAULT_CONFIG, help="fichier YAML de configuration")
    parser.add_argument("--limit", type=int, default=None, help="nombre de photos (essai rapide)")
    args = parser.parse_args(argv)
    config = load_yaml(args.config)
    external = config["external"]
    try:
        build_external(external, config["registry"].get(external["dataset_id"]), args.limit)
    except (ValueError, FileNotFoundError) as exc:
        parser.exit(1, f"Erreur : {exc}\n")


if __name__ == "__main__":
    main()
