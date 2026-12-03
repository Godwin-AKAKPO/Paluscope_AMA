"""Construction du dataset tabulaire : dossiers d'images → features.parquet.

Commande :
    uv run paluscope-build-dataset                       (configuration par défaut)
    uv run paluscope-build-dataset --limit 200           (200 images par classe : test rapide)

Étapes, pour chaque image (en parallèle sur plusieurs processus) :
    1. lecture et empreinte SHA-256 ;
    2. identifiants patient / champ / cellule tirés du nom de fichier ;
    3. segmentation de la cellule, contrôle qualité, extraction des features.
Puis, sur l'ensemble :
    4. détection des doublons exacts (même SHA-256) ;
    5. sélection des images "éligibles" (lisibles, non rejetées par le QC,
       non doublons, avec un patient identifié) ;
    6. découpage train / val / test PAR PATIENT (paluscope_core.splitting) ;
    7. écriture de features.parquet (une ligne par image) et manifest.json
       (tout ce qu'il faut pour savoir comment le fichier a été produit).
"""

from __future__ import annotations

import argparse
import os
import time
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
from typing import Any

import pandas as pd

from paluscope_core.features import FEATURE_VERSION, extract_features, feature_names
from paluscope_core.io import SUPPORTED_EXTENSIONS, ImageLoadError, load_image_rgb, sha256_bytes
from paluscope_core.quality import QualityStatus, assess_quality
from paluscope_core.registry import DATASET_CATALOG, parse_nih_filename
from paluscope_core.splitting import grouped_split

from .common import environment_versions, load_yaml, resolve_path, utc_now_iso, write_json

DEFAULT_CONFIG = "ml/configs/dataset.yaml"


def process_image(task: tuple[str, int, str]) -> dict[str, Any]:
    """Traite UNE image et renvoie une ligne du futur tableau.

    Fonction de niveau module (et non imbriquée) : c'est une exigence de
    ProcessPoolExecutor, qui doit pouvoir l'envoyer aux processus enfants.
    Ne lève jamais d'exception : une image illisible donne une ligne avec
    `load_error` renseigné, pour qu'elle apparaisse dans les statistiques.
    """
    path_str, label, class_name = task
    path = Path(path_str)
    info = parse_nih_filename(path.stem)
    row: dict[str, Any] = {
        "image_id": path.stem,
        "filepath": str(path),
        "label": label,
        "label_name": class_name,
        "patient_id": info.patient_id,
        "field_id": info.field_id,
        "cell_index": info.cell_index,
        "sha256": None,
        "width": None,
        "height": None,
        "load_error": None,
    }
    try:
        raw = path.read_bytes()
        row["sha256"] = sha256_bytes(raw)
        rgb = load_image_rgb(raw)
    except (OSError, ImageLoadError) as exc:
        row["load_error"] = str(exc)
        row["qc_status"] = QualityStatus.REJECTED.value
        row["qc_reasons"] = f"Fichier illisible : {exc}"
        return row

    row["height"], row["width"] = int(rgb.shape[0]), int(rgb.shape[1])
    extraction = extract_features(rgb)
    report = assess_quality(rgb, seg=extraction.segmentation)
    row["qc_status"] = report.status.value
    row["qc_reasons"] = " | ".join(report.reasons)
    # Les mesures de qualité sont gardées (préfixe qc_) pour l'analyse, mais ne
    # sont PAS données aux modèles : ce ne sont pas des features biologiques.
    for key, value in report.to_dict()["metrics"].items():
        row[f"qc_{key}"] = value
    row["n_non_finite_features"] = extraction.n_non_finite
    row.update(extraction.values)
    return row


def scan_classes(classes: list[dict], limit: int | None) -> list[tuple[str, int, str]]:
    """Liste (chemin, étiquette, nom de classe) de toutes les images à traiter."""
    tasks: list[tuple[str, int, str]] = []
    for cls in classes:
        folder = resolve_path(cls["dir"])
        if not folder.is_dir():
            raise FileNotFoundError(
                f"Dossier introuvable : {folder}. Voir data/README.md pour obtenir les données."
            )
        # sorted() : ordre identique d'une exécution à l'autre (reproductibilité).
        files = sorted(
            p for p in folder.iterdir() if p.is_file() and p.suffix.lower() in SUPPORTED_EXTENSIONS
        )
        if limit:
            files = files[:limit]
        tasks.extend((str(p), int(cls["label"]), cls["name"]) for p in files)
    return tasks


def build(config: dict, limit: int | None = None, workers: int | None = None) -> dict:
    """Exécute toute la construction et renvoie le manifest."""
    started = time.perf_counter()
    tasks = scan_classes(config["classes"], limit)
    n_workers = workers or config.get("workers") or os.cpu_count() or 1
    print(f"[dataset] {len(tasks)} images à traiter avec {n_workers} processus…")

    with ProcessPoolExecutor(max_workers=n_workers) as pool:
        # chunksize : envoie les tâches par paquets de 64 (moins d'allers-retours).
        rows = list(pool.map(process_image, tasks, chunksize=64))
    df = pd.DataFrame(rows)

    # --- Doublons exacts : on garde la première occurrence -----------------
    has_hash = df["sha256"].notna()
    df["is_duplicate"] = False
    df.loc[has_hash, "is_duplicate"] = df.loc[has_hash].duplicated("sha256", keep="first")
    # Même contenu sous deux étiquettes différentes = annotation contradictoire.
    label_conflicts = (
        df[has_hash].groupby("sha256")["label"].nunique().pipe(lambda s: int((s > 1).sum()))
    )

    # --- Éligibilité à l'apprentissage --------------------------------------
    df["eligible"] = (
        df["load_error"].isna()
        & (df["qc_status"] != QualityStatus.REJECTED.value)
        & ~df["is_duplicate"]
        & df["patient_id"].notna()
    )

    # --- Découpage par patient, sur les seules lignes éligibles --------------
    split_cfg = config["split"]
    eligible = df[df["eligible"]]
    split, split_report = grouped_split(
        eligible,
        group_col=split_cfg["group_column"],
        label_col="label",
        ratios=split_cfg["ratios"],
        seed=int(split_cfg["seed"]),
    )
    df["split"] = "excluded"
    df.loc[split.index, "split"] = split
    if split_report.leaked_groups:  # garde-fou : ne doit jamais arriver
        raise RuntimeError(f"Fuite détectée entre partitions : {split_report.leaked_groups}")

    # --- Écriture ------------------------------------------------------------
    out_dir = resolve_path(config["output_dir"])
    out_dir.mkdir(parents=True, exist_ok=True)
    features_path = out_dir / "features.parquet"
    df.to_parquet(features_path, index=False)

    qc_by_label = (
        df.groupby(["label_name", "qc_status"]).size().unstack(fill_value=0).to_dict("index")
    )
    manifest = {
        "dataset_id": config["dataset_id"],
        "created_at_utc": utc_now_iso(),
        "duration_seconds": round(time.perf_counter() - started, 1),
        "feature_version": FEATURE_VERSION,
        "feature_names": list(feature_names()),
        "n_features": len(feature_names()),
        "label_mapping": {c["name"]: int(c["label"]) for c in config["classes"]},
        "limit_per_class": limit,
        "counts": {
            "images_scanned": int(len(df)),
            "unreadable": int(df["load_error"].notna().sum()),
            "duplicates": int(df["is_duplicate"].sum()),
            "label_conflicts": label_conflicts,
            "missing_patient_id": int(df["patient_id"].isna().sum()),
            "eligible": int(df["eligible"].sum()),
            "patients": int(df["patient_id"].nunique()),
            "per_class": df["label_name"].value_counts().to_dict(),
        },
        "quality_by_class": qc_by_label,
        "split": split_report.to_dict(),
        "catalog": DATASET_CATALOG.get(config["dataset_id"], {}),
        "files": {"features": features_path.name},
        "config": config,
        "environment": environment_versions(),
    }
    write_json(out_dir / "manifest.json", manifest)
    print(f"[dataset] terminé en {manifest['duration_seconds']} s → {features_path}")
    print(
        f"[dataset] éligibles : {manifest['counts']['eligible']} / {len(df)} ; "
        f"split (cellules) : {split_report.rows_per_split}"
    )
    return manifest


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(description="Construit le dataset de features PaluScope.")
    parser.add_argument("--config", default=DEFAULT_CONFIG, help="fichier YAML de configuration")
    parser.add_argument(
        "--limit", type=int, default=None, help="nombre max d'images PAR CLASSE (test rapide)"
    )
    parser.add_argument("--workers", type=int, default=None, help="nombre de processus")
    parser.add_argument("--output-dir", default=None, help="remplace output_dir de la config")
    args = parser.parse_args(argv)

    config = load_yaml(args.config)
    if args.output_dir:
        config["output_dir"] = args.output_dir
    build(config, limit=args.limit, workers=args.workers)


if __name__ == "__main__":
    main()
