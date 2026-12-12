"""Exporte les données des apps Streamlit des Phases 0 et 1 pour le frontend React.

Les pages React « Phase 0 » et « Phase 1 » montrent exactement ce que montraient les
apps Streamlit. Les calculs de la Phase 1 portent sur des fichiers déjà produits par
son pipeline (rapports, features, manifest) et sur 10 images d'exemple : on les fait
ici une fois, avec le code d'origine de la Phase 1, et on écrit le résultat dans
web/public/phases/. La Phase 0, elle, calcule à la demande via l'API
(POST /api/v1/phase0/analyze) ; on copie seulement ses 6 images d'exemple.

Lancement (avec l'environnement Python du dépôt PaluScope, qui a pandas/pyarrow/cv2) :

    ../PaluScope/.venv/bin/python web/scripts/export_phases.py --source ../PaluScope

Les mêmes appels que dans Phase_1/app.py sont repris (mêmes échantillons avec
random_state=42, mêmes 10 premières images de data/cleaned/Parasitized).
"""

from __future__ import annotations

import argparse
import json
import shutil
import sys
from pathlib import Path

import cv2
import numpy as np
import pandas as pd

OUT = Path(__file__).resolve().parents[1] / "public" / "phases"


def _clean(v):
    """Valeurs JSON propres (pas de NaN, types NumPy convertis)."""
    if isinstance(v, dict):
        return {k: _clean(x) for k, x in v.items()}
    if isinstance(v, (list, tuple)):
        return [_clean(x) for x in v]
    if isinstance(v, (np.integer,)):
        return int(v)
    if isinstance(v, (np.floating, float)):
        f = float(v)
        return None if np.isnan(f) else round(f, 6)
    if isinstance(v, np.bool_):
        return bool(v)
    return v


def _write(path: Path, data) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(_clean(data), ensure_ascii=False, separators=(",", ":")), encoding="utf-8")


def _png(path: Path, rgb_or_gray: np.ndarray) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    arr = rgb_or_gray
    if arr.ndim == 3:
        arr = cv2.cvtColor(arr, cv2.COLOR_RGB2BGR)
    cv2.imwrite(str(path), arr)


def export_phase0(src: Path) -> None:
    raw = src / "Phase_0" / "data" / "raw"
    dest = OUT / "phase0" / "samples"
    if dest.exists():
        shutil.rmtree(dest)
    dest.mkdir(parents=True)
    samples = []
    for pattern in ("*.png", "*.jpg", "*.jpeg"):
        for p in raw.glob(pattern):
            shutil.copy2(p, dest / p.name)
            samples.append(p.name)
    _write(OUT / "phase0" / "samples.json", sorted(samples))
    print(f"Phase 0 : {len(samples)} images d'exemple")


def export_phase1(src: Path) -> None:
    root = src / "Phase_1"
    sys.path.insert(0, str(root / "src"))
    from candidates.segmenter import detect_candidate_regions
    from normalization.reinhard import reinhard_color_transfer

    out = OUT / "phase1"
    if out.exists():
        shutil.rmtree(out)
    reports = root / "outputs" / "reports"

    summary = json.loads((reports / "cleaning_summary_report.json").read_text(encoding="utf-8"))
    insp = pd.read_parquet(reports / "cleaning_inspection_full.parquet")
    feats = pd.read_parquet(next((root / "outputs" / "features").glob("*.parquet")))
    manifest = json.loads(next(reports.glob("manifest_*.json")).read_text(encoding="utf-8"))
    dups = json.loads((reports / "advanced_duplicates_report.json").read_text(encoding="utf-8"))

    # --- Étape 1 : dimensions (même échantillon que px.scatter dans app.py) ---
    valid = insp[insp["quality_status"] == "ACCEPTABLE"]
    dims = valid.sample(min(2000, len(valid)), random_state=42)
    dims_points = [[int(w), int(h), 1 if c == "Parasitized" else 0]
                   for w, h, c in zip(dims["width"], dims["height"], dims["category"])]

    # Doublons perceptuels : copie des deux images de chaque paire.
    for p in dups.get("duplicates_list", []):
        for side in ("a", "b"):
            f = root / "data" / "cleaned" / p[f"category_{side}"] / p[f"image_{side}"]
            if f.exists():
                d = out / "duplicates" / p[f"category_{side}"] / p[f"image_{side}"]
                d.parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(f, d)

    # --- Étape 2 : fichiers rejetés (hors Thumbs.db) ---
    rejected = insp[insp["quality_status"] == "REJECTED"].copy()
    rej_rows = []
    for _, r in rejected[~rejected["filename"].str.endswith(".db")].iterrows():
        f = Path(r["filepath"])
        if f.exists():
            d = out / "rejected" / r["filename"]
            d.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(f, d)
        rej_rows.append({k: r[k] for k in ("filename", "quality_notes", "pct_underexposed", "width", "height", "category")})

    # --- Étapes 3 et 4 : les 10 premières images de data/cleaned/Parasitized ---
    par_dir = root / "data" / "cleaned" / "Parasitized"
    sample_images = list(par_dir.glob("*.png"))[:10]
    norm_rows, cand_rows = [], []
    edges = np.linspace(0, 256, 33)
    for p in sample_images:
        rgb = cv2.cvtColor(cv2.imread(str(p)), cv2.COLOR_BGR2RGB)
        rgb_norm, _ = reinhard_color_transfer(rgb)
        _png(out / "samples" / p.name, rgb)
        _png(out / "normalized" / p.name, rgb_norm)
        hist = {
            "orig": [np.histogram(rgb[:, :, i].ravel(), bins=edges)[0].tolist() for i in range(3)],
            "norm": [np.histogram(rgb_norm[:, :, i].ravel(), bins=edges)[0].tolist() for i in range(3)],
        }
        norm_rows.append({"name": p.name, "hist": hist})

        _, mask, cand_df = detect_candidate_regions(rgb, p.name)
        annotated = rgb.copy()
        for _, row in cand_df.iterrows():
            bx, by, bw, bh = int(row["x"]), int(row["y"]), int(row["width"]), int(row["height"])
            cv2.rectangle(annotated, (bx, by), (bx + bw, by + bh), (255, 0, 0), 2)
        _png(out / "mask" / p.name, (mask * 255).astype(np.uint8))
        _png(out / "annotated" / p.name, annotated)
        cols = ["candidate_id", "x", "y", "width", "height", "area", "circularity", "aspect_ratio"]
        cand_rows.append({"name": p.name,
                          "rows": cand_df[cols].to_dict(orient="records") if not cand_df.empty else []})

    # --- Étape 5 : explorateur des features (même échantillon de 1 500 lignes) ---
    feature_cols = [c for c in feats.columns if c.startswith(("geom_", "color_", "glcm_", "lbp_", "hog_"))]
    fs = feats.sample(min(1500, len(feats)), random_state=42)
    sample_cols = [c for c in ["patch_id", "geom_area", "geom_circularity", "color_rgb_r_mean",
                               "glcm_contrast_mean", "lbp_bin_0"] if c in feats.columns]
    if not sample_cols:
        sample_cols = list(feats.columns[:6])
    features = {
        "n_rows": len(feats),
        "n_cols": len(feats.columns),
        "feature_cols": feature_cols,
        "foreground_ratio": fs["foreground_ratio"].tolist(),
        "values": {c: fs[c].tolist() for c in feature_cols},
        "head_cols": sample_cols,
        "head": feats[sample_cols].head(10).to_dict(orient="records"),
    }

    # --- Étape 6 : téléchargements (mêmes fichiers que les st.download_button) ---
    dl = out / "downloads"
    dl.mkdir(parents=True, exist_ok=True)
    (dl / "manifest_phase1.json").write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    insp[["filename", "category", "quality_status", "quality_notes", "sharpness_laplacian",
          "pct_underexposed"]].to_csv(dl / "audit_qualite_nettoyage.csv", index=False)
    feats.to_csv(dl / "dataset_features_85.csv", index=False)

    _write(out / "data.json", {
        "summary": summary,
        "dims": dims_points,
        "duplicates": {
            "pairs": dups.get("duplicates_list", []),
            "exact_file_duplicate_groups": dups.get("exact_file_duplicate_groups", 0),
            "exact_pixel_duplicate_groups": dups.get("exact_pixel_duplicate_groups", 0),
        },
        "rejected": rej_rows,
        "normalization": norm_rows,
        "candidates": cand_rows,
        "split_report": manifest.get("split_report", {}),
    })
    _write(out / "features.json", features)
    print(f"Phase 1 : {len(dims_points)} points, {len(dups.get('duplicates_list', []))} paires, "
          f"{len(rej_rows)} rejets, {len(sample_images)} images d'exemple, {len(feature_cols)} features")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--source", type=Path, required=True, help="Dossier du dépôt PaluScope (Phase_0, Phase_1).")
    args = parser.parse_args()
    export_phase0(args.source.resolve())
    export_phase1(args.source.resolve())
