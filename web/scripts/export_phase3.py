"""Exporte les résultats de la Phase 3 pour les pages React « Phase 3 ».

Tout vient des fichiers déjà produits par `make phase3-explore`, `make phase3-external`
et `make phase3-transfer`. Rien n'est réentraîné. À relancer après chacune de ces
commandes :

    uv run python web/scripts/export_phase3.py        (ou : make phase3-web)

Les planches d'erreurs montrent un tirage AU HASARD (graine 42), pas les pires cas :
les scores extrêmes donneraient une fausse idée des erreurs habituelles.
"""

from __future__ import annotations

import json
import shutil
from pathlib import Path

import numpy as np
import pandas as pd
from PIL import Image, ImageDraw
from sklearn.decomposition import PCA
from sklearn.metrics import roc_auc_score, roc_curve
from sklearn.preprocessing import StandardScaler

from paluscope_ml import model_store
from paluscope_ml.common import load_yaml, read_json, resolve_path
from paluscope_ml.phase3.transfer import photo_device, predict

OUT = Path(__file__).resolve().parents[1] / "public" / "phases" / "phase3"
SEED = 42
RED, BLUE = "#d0021b", "#2f6fb0"
KEY_FEATURES = ("chrom_area_ratio", "chrom_a_shift", "chrom_darkest_z")


def clean(v):
    """Valeurs JSON : pas de NaN, types NumPy convertis, 4 décimales."""
    if isinstance(v, dict):
        return {str(k): clean(x) for k, x in v.items()}
    if isinstance(v, (list, tuple, np.ndarray)):
        return [clean(x) for x in v]
    if isinstance(v, (bool, np.bool_)):
        return bool(v)
    if isinstance(v, np.integer):
        return int(v)
    if isinstance(v, (float, np.floating)):
        return None if np.isnan(v) else round(float(v), 4)
    return v


def save_crop(row, name: str) -> str:
    """Vignette carrée autour d'une cellule d'une photo ougandaise."""
    with Image.open(row.filepath) as im:
        cx, cy = (row.x0 + row.x1) / 2, (row.y0 + row.y1) / 2
        half = max(row.x1 - row.x0, row.y1 - row.y0) * 0.62
        box = [round(v) for v in (cx - half, cy - half, cx + half, cy + half)]
        im.convert("RGB").crop(box).resize((176, 176), Image.LANCZOS).save(OUT / name, quality=86)
    return name


def save_field(cells: pd.DataFrame, name: str) -> dict:
    """Photo entière avec les cellules découpées ; en rouge, les parasitées."""
    with Image.open(cells.filepath.iloc[0]) as im:
        photo = im.convert("RGB")
    example = photo.copy()  # la même photo, sans cadre, pour essayer le découpage sur le site
    example.thumbnail((1920, 1920), Image.LANCZOS)
    example.save(OUT / name.replace("photo", "exemple"), quality=90)
    factor = 1400 / photo.width
    photo = photo.resize((1400, round(photo.height * factor)), Image.LANCZOS)
    draw = ImageDraw.Draw(photo)
    for c in cells.sort_values("label").itertuples():  # les rouges par-dessus
        xy = [v * factor for v in (c.x0, c.y0, c.x1, c.y1)]
        draw.rectangle(xy, outline=RED if c.label else BLUE, width=5 if c.label else 2)
    photo.save(OUT / name, quality=80)
    return {"file": name, "device": cells.device.iloc[0], "n_cells": len(cells),
            "n_parasitized": int(cells.label.sum())}  # fmt: skip


def main() -> None:
    config = load_yaml("ml/configs/phase3.yaml")
    explore = read_json(resolve_path("artifacts/phase3/explore/report.json"))
    report = read_json(resolve_path("artifacts/phase3/transfer/report.json"))
    nih_dir, ext_dir = (resolve_path(config["transfer"][k]) for k in ("nih_dir", "external_dir"))
    manifest = read_json(ext_dir / "manifest.json")
    names = manifest["feature_names"]
    nih = pd.read_parquet(nih_dir / "features.parquet")
    cells = pd.read_parquet(ext_dir / manifest["files"]["raw"])
    threshold = report["threshold"]
    model = model_store.load_model(config["transfer"]["artifacts_dir"], report["model_id"])
    cells["score"] = predict(model, cells, names)
    cells["device"] = cells.filepath.map({p: photo_device(p) for p in cells.filepath.unique()})
    y, found = cells.label.to_numpy() == 1, cells.score.to_numpy() >= threshold
    if int((y & found).sum()) != report["results"]["externe"]["tp"]:
        raise SystemExit("Scores différents du rapport : relancer `make phase3-transfer`.")

    # Fichiers remplacés sur place : si le dossier était supprimé puis recréé, le serveur
    # de développement (Vite) ne le verrait plus jusqu'à son redémarrage.
    OUT.mkdir(parents=True, exist_ok=True)
    rng = np.random.default_rng(SEED)

    # --- PCA apprise sur l'entraînement NIH, puis appliquée à l'Ouganda ---------
    train = nih[(nih.split == "train") & nih.eligible]
    scaler = StandardScaler().fit(train[names].to_numpy())
    pca = PCA(n_components=2, random_state=SEED).fit(scaler.transform(train[names].to_numpy()))
    train_xy = pca.transform(scaler.transform(train[names].to_numpy()))
    ext_xy = pca.transform(scaler.transform(cells[names].to_numpy()))
    pick = rng.choice(len(train), 1500, replace=False)
    patients = explore["pca"]["patients_shown"][:6]
    by_patient = []
    for i, p in enumerate(patients):
        rows = np.flatnonzero(train.patient_id.to_numpy() == p)
        rows = rng.choice(rows, min(120, len(rows)), replace=False)
        by_patient += [[*train_xy[r], i] for r in rows]
    pick_n, pick_e = rng.choice(len(train), 900, False), rng.choice(len(cells), 900, False)

    # --- Vérifications complémentaires ------------------------------------------
    fpr, tpr, _ = roc_curve(y, cells.score)
    nih_spec = report["results"]["NIH (test)"]["specificity"]
    test = nih[(nih.split == "test") & nih.eligible]
    test_score = predict(model, test, names)
    spot, test_spot = cells.chrom_n_blobs > 0, test.chrom_n_blobs > 0
    checks = {
        "sensitivity_at_nih_specificity": tpr[np.searchsorted(fpr, 1 - nih_spec, "right") - 1],
        "spot_rate_parasitized": spot[y].mean(),
        "auc_with_spot_nih": roc_auc_score(test.label[test_spot], test_score[test_spot]),
        "auc_with_spot": roc_auc_score(cells.label[spot], cells.score[spot]),
    }

    # --- Répartitions de deux mesures de la tache (cellules parasitées) ----------
    a, b = test.label.to_numpy() == 1, y
    histograms = {}
    for f, top in (("chrom_area_ratio", 0.06), ("chrom_a_shift", 50.0)):
        edges = np.linspace(0, top, 21)
        histograms[f] = {"edges": edges * (100 if f == "chrom_area_ratio" else 1)}
        for key, values in (("nih", test[f][a]), ("ouganda", cells[f][b])):
            counts, _ = np.histogram(values.clip(0, top), edges)
            histograms[f][key] = 100 * counts / len(values)
    drift = pd.read_csv(resolve_path("artifacts/phase3/transfer/6_derive_raw.csv"))
    drift = drift.set_index("feature")

    # --- Images -----------------------------------------------------------------
    errors = {}
    for key, mask in (("missed", y & ~found), ("false_alarm", ~y & found), ("found", y & found)):
        rows = cells[mask].sample(12, random_state=SEED)
        errors[key] = [
            {"file": save_crop(r, f"{key}_{i}.jpg"), "score": r.score, "device": r.device}
            for i, r in enumerate(rows.itertuples())
        ]
    fields = []
    for _device, group in cells.groupby("device"):
        counts = group.groupby("field_id").label.agg(["sum", "size"])
        good = counts[counts["sum"].between(4, 8) & (counts["size"] >= counts["size"].median())]
        chosen = good.sample(1, random_state=SEED).index[0]
        fields.append(save_field(group[group.field_id == chosen], f"photo_{len(fields)}.jpg"))
    atypical = []
    table = pd.read_csv(resolve_path("artifacts/phase3/explore/3_atypiques_a_examiner.csv"))
    for r in table.head(12).itertuples():
        name = f"atypique_{r.rank}.png"
        shutil.copyfile(r.filepath, OUT / name)
        atypical.append({"file": name, "rank": r.rank, "label": r.label, "hint": r.hint})

    h = explore["hierarchical"]
    data = {
        "created_at_utc": report["created_at_utc"],
        "model_id": report["model_id"],
        "results": report["results"],
        "by_device": report["results_by_device"],
        "counts": manifest["counts"],
        "checks": checks,
        "drift": {f: drift.loc[f].to_dict() for f in (*KEY_FEATURES, "lbp_bin_1")},
        "histograms": histograms,
        "n_errors": report["errors"]["n_errors"],
        "explore": {
            "n_cells": explore["n_cells"],
            "n_patients": explore["n_patients"],
            "axes": explore["pca"]["axes"][:3],
            "kmeans2": explore["kmeans"][0],
            "families": {
                "silhouette": h["silhouette_by_k"][str(h["k"])],
                "groups": [
                    {k: c[k] for k in ("n_patients", "n_infected")} for c in h["clusters"].values()
                ],
            },
            "atypical": {
                k: explore["atypical"][k] for k in ("n_total", "positive_rate", "test_errors")
            },
        },
        "pca": {
            "by_class": [[*train_xy[i], int(train.label.iloc[i])] for i in pick],
            "patients": patients,
            "by_patient": by_patient,
            "by_dataset": [[*train_xy[i], 0] for i in pick_n] + [[*ext_xy[i], 1] for i in pick_e],
        },
        "errors": errors,
        "fields": fields,
        "atypical": atypical,
    }  # fmt: skip
    text = json.dumps(clean(data), ensure_ascii=False, separators=(",", ":"))
    (OUT / "data.json").write_text(text, encoding="utf-8")
    size = sum(p.stat().st_size for p in OUT.iterdir()) / 1e6
    print(f"{OUT} : {len(list(OUT.iterdir()))} fichiers, {size:.1f} Mo")


if __name__ == "__main__":
    main()
