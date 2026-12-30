"""Points 6, 7 et 8 : dérive, test du champion ailleurs, analyse des erreurs.

Commande :
    uv run paluscope-phase3-transfer          (ou : make phase3-transfer)

Le champion de la Phase 2 est utilisé SANS réentraînement et avec le MÊME seuil :
on mesure ce qui se passerait si l'outil était installé tel quel ailleurs.
"""

from __future__ import annotations

import argparse
from typing import Any

import numpy as np
import pandas as pd
from PIL import Image
from scipy.stats import ks_2samp
from sklearn.decomposition import PCA
from sklearn.preprocessing import StandardScaler

from .. import model_store
from ..common import (
    environment_versions,
    load_yaml,
    read_json,
    resolve_path,
    utc_now_iso,
    write_json,
)
from ..evaluate import all_metrics
from . import figures

DEFAULT_CONFIG = "ml/configs/phase3.yaml"
SCORES = ("sensitivity", "specificity", "precision", "f1", "roc_auc")


# -----------------------------------------------------------------------------
# Point 6 — Dérive
# -----------------------------------------------------------------------------
def forest_importances(artifacts_dir: str) -> dict[str, float]:
    """Importances de la forêt aléatoire (le champion n'en fournit pas)."""
    for model_id in reversed(model_store.list_model_ids(artifacts_dir)):
        if model_id.startswith("random_forest"):
            values = model_store.load_card(artifacts_dir, model_id)["importances"]["native"][
                "values"
            ]
            return {v["feature"]: v["importance"] for v in values}
    return {}


def drift_table(
    nih: pd.DataFrame, other: pd.DataFrame, names: list[str], importances: dict[str, float]
) -> pd.DataFrame:
    """Écart de Kolmogorov-Smirnov par feature : saines ↔ saines, parasitées ↔ parasitées.

    On n'affiche pas de p-valeur : avec des milliers de cellules, le moindre
    écart serait « significatif ». C'est la TAILLE de l'écart (0 à 1) qui compte.
    """
    rows = []
    for name in names:
        row: dict[str, Any] = {"feature": name, "importance": importances.get(name, np.nan)}
        gaps = []
        for label, suffix in ((0, "healthy"), (1, "parasitized")):
            a = nih.loc[nih["label"] == label, name]
            b = other.loc[other["label"] == label, name]
            gap = float(ks_2samp(a, b).statistic) if len(a) and len(b) else np.nan
            row[f"ks_{suffix}"] = gap
            row[f"median_nih_{suffix}"] = float(a.median())
            row[f"median_other_{suffix}"] = float(b.median())
            gaps.append(gap)
        row["ks"] = float(np.nanmean(gaps))
        row["danger"] = row["ks"] * row["importance"]
        rows.append(row)
    return pd.DataFrame(rows).sort_values("ks", ascending=False).reset_index(drop=True)


# -----------------------------------------------------------------------------
# Point 7 — Test et erreurs
# -----------------------------------------------------------------------------
def predict(model: Any, df: pd.DataFrame, names: list[str]) -> np.ndarray:
    return model.predict_proba(df[names].to_numpy(dtype=np.float64))[:, 1]


def outcome(y: np.ndarray, scores: np.ndarray, threshold: float) -> np.ndarray:
    predicted = scores >= threshold
    return np.select(
        [predicted & (y == 1), ~predicted & (y == 1), predicted & (y == 0)],
        ["vrai positif", "parasite manqué", "fausse alerte"],
        "vrai négatif",
    )


def error_concentration(errors: pd.DataFrame) -> dict[str, Any]:
    """Les erreurs viennent-elles de quelques photos seulement ?"""
    per_field = errors["field_id"].value_counts()
    if per_field.empty:
        return {"n_errors": 0}
    share = per_field.cumsum() / per_field.sum()
    return {
        "n_errors": int(per_field.sum()),
        "fields_with_errors": int(len(per_field)),
        "fields_for_half_of_errors": int((share < 0.5).sum() + 1),
        "worst_fields": per_field.head(10).to_dict(),
    }


def photo_device(path: str) -> str:
    """Modèle du téléphone, écrit par l'appareil dans la photo (EXIF, champ 272)."""
    with Image.open(path) as photo:
        return str(photo.getexif().get(272, "")).strip("\x00 ") or "non précisé"


def scores_by_device(cells: pd.DataFrame, threshold: float) -> dict[str, dict[str, float]]:
    """Mêmes scores, téléphone par téléphone (« appareil A → appareil B »)."""
    return {
        str(device): {
            "fields": int(g["field_id"].nunique()),
            **all_metrics(g["label"].to_numpy(), g["score"].to_numpy(), threshold),
        }
        for device, g in cells.groupby("device")
    }


def interpret(nih: dict[str, float], other: dict[str, float]) -> str:
    """Grille de lecture du plan. Les limites (0,03 et 0,10) sont des repères, pas des lois."""
    auc_drop = nih["roc_auc"] - other["roc_auc"]
    rate_drop = max(nih[k] - other[k] for k in ("sensitivity", "specificity"))
    if not np.isfinite(auc_drop):
        return "ROC-AUC indéfini : une seule classe présente."
    if auc_drop <= 0.03 and rate_drop <= 0.10:
        return "Scores proches de NIH : le modèle résiste bien à ce changement."
    if auc_drop <= 0.03:
        return "Le classement tient mais le seuil n'est plus adapté à ces images."
    return "Le classement lui-même se dégrade : le modèle reconnaît moins bien le parasite."


def transfer(config: dict[str, Any]) -> dict[str, Any]:
    nih_dir, ext_dir = resolve_path(config["nih_dir"]), resolve_path(config["external_dir"])
    nih_manifest = read_json(nih_dir / "manifest.json")
    if not (ext_dir / "manifest.json").is_file():
        raise FileNotFoundError(f"{ext_dir} absent : lancer d'abord `make phase3-external`.")
    ext_manifest = read_json(ext_dir / "manifest.json")
    if nih_manifest["feature_version"] != ext_manifest["feature_version"]:
        raise ValueError("Versions de features différentes : reconstruire les deux jeux.")
    champion = model_store.get_champion(config["artifacts_dir"])
    if champion is None:
        raise FileNotFoundError("Aucun champion : lancer d'abord `make train`.")
    model_id = champion["model_id"]
    card = model_store.load_card(config["artifacts_dir"], model_id)
    model = model_store.load_model(config["artifacts_dir"], model_id)
    names, threshold = card["feature_names"], float(card["threshold"]["value"])

    nih = pd.read_parquet(nih_dir / nih_manifest["files"]["features"])
    train, test = nih[nih["split"] == "train"], nih[nih["split"] == "test"]
    external = {k: pd.read_parquet(ext_dir / f) for k, f in ext_manifest["files"].items()}
    if not external["raw"]["image_id"].equals(external["reinhard"]["image_id"]):
        raise ValueError("Les deux tableaux n'ont pas les mêmes cellules : comparaison impossible.")
    out = resolve_path(config["output_dir"])
    out.mkdir(parents=True, exist_ok=True)

    # --- Point 6 : dérive, avant de regarder le moindre score -----------------
    importances = forest_importances(config["artifacts_dir"])
    drift = {k: drift_table(train, df, names, importances) for k, df in external.items()}
    for kind, table in drift.items():
        table.to_csv(out / f"6_derive_{kind}.csv", index=False)
    figures.drift_quadrant(drift["raw"], out / "6_derive.png")
    n = min(len(train), len(external["raw"]), 4000)
    pair = [d.sample(n, random_state=int(config["seed"])) for d in (train, external["raw"])]
    joint = StandardScaler().fit_transform(pd.concat(pair)[names].to_numpy(dtype=np.float64))
    pca = PCA(2, random_state=int(config["seed"])).fit(joint)
    domain = np.repeat(["NIH", ext_manifest["dataset_id"]], n)
    figures.domains(pca.transform(joint), domain, pca.explained_variance_ratio_, out / "6_pca.png")

    # --- Points 7 et 8 : même modèle, même seuil -------------------------------
    results: dict[str, dict[str, float]] = {}
    sets = {
        "NIH (test)": test,
        "externe": external["raw"],
        "externe normalisé": external["reinhard"],
    }
    for name, df in sets.items():
        results[name] = all_metrics(df["label"].to_numpy(), predict(model, df, names), threshold)
    cells = external["raw"].copy()
    cells["score"] = predict(model, cells, names)
    cells["outcome"] = outcome(cells["label"].to_numpy(), cells["score"].to_numpy(), threshold)
    cells["device"] = cells["filepath"].map(
        {p: photo_device(p) for p in cells["filepath"].unique()}
    )
    by_device = scores_by_device(cells, threshold)
    cells["score_reinhard"] = predict(model, external["reinhard"], names)
    errors = cells[cells["outcome"].isin(["parasite manqué", "fausse alerte"])].copy()
    # Les erreurs les plus franches d'abord ; la cause est à remplir à l'œil.
    errors["gap"] = (errors["score"] - threshold).abs()
    errors = errors.sort_values("gap", ascending=False)
    columns = [
        "image_id", "filepath", "outcome", "score", "score_reinhard", "device",
        "artifact", "qc_status", "x0", "y0", "x1", "y1",
    ]  # fmt: skip
    listing = errors[columns].assign(cause="")
    review = out / "7_erreurs_a_examiner.csv"
    if review.exists():  # ne jamais écraser un examen déjà commencé
        previous = pd.read_csv(review, dtype=str, keep_default_na=False).set_index("image_id")
        listing["cause"] = listing["image_id"].map(previous["cause"]).fillna("")
    listing.to_csv(review, index=False)
    half = int(config["board_size"]) // 2
    board = pd.concat(
        [errors[errors["outcome"] == o].head(half) for o in ("parasite manqué", "fausse alerte")]
    )
    if len(board):
        figures.error_board(board, out / "7_planche_erreurs.png")
    figures.score_bars(
        {k: {s: m[s] for s in SCORES} for k, m in results.items()}, out / "7_scores.png"
    )

    warnings = []
    counts = ext_manifest["counts"]
    if ext_manifest["exhaustive_annotations"] is not True:
        warnings.append(
            "Annotations non garanties complètes : des « fausses alertes » peuvent être de vrais "
            "parasites non annotés. Spécificité, précision et ROC-AUC sont à prendre avec prudence."
        )
    if counts["parasite_cells_lost"]:
        warnings.append(
            f"{counts['parasite_cells_lost']} cellules parasitées sur "
            f"{counts['parasite_cells_annotated']} ont été perdues au découpage : la sensibilité "
            "affichée ne porte que sur les autres."
        )
    report = {
        "created_at_utc": utc_now_iso(),
        "model_id": model_id,
        "threshold": threshold,
        "external_dataset": ext_manifest["dataset_id"],
        "external_counts": counts,
        "results": results,
        "results_by_device": by_device,
        "reading": interpret(results["NIH (test)"], results["externe"]),
        "most_shifted": drift["raw"].head(10).to_dict("records"),
        "most_dangerous": drift["raw"].nlargest(10, "danger").to_dict("records"),
        "errors": error_concentration(errors),
        "warnings": warnings,
        "environment": environment_versions(),
    }
    write_json(out / "report.json", report)
    for name, m in results.items():
        print(f"[phase 3] {name:18s} " + "  ".join(f"{s}={m[s]:.3f}" for s in SCORES))
    for name, m in by_device.items():
        print(f"[phase 3] {name:18s} " + "  ".join(f"{s}={m[s]:.3f}" for s in SCORES))
    print(f"[phase 3] {report['reading']}")
    for warning in warnings:
        print(f"[phase 3] ATTENTION : {warning}")
    return report


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(description="Phase 3 : dérive et test hors de NIH.")
    parser.add_argument("--config", default=DEFAULT_CONFIG, help="fichier YAML de configuration")
    args = parser.parse_args(argv)
    try:
        transfer(load_yaml(args.config)["transfer"])
    except (ValueError, FileNotFoundError) as exc:
        parser.exit(1, f"Erreur : {exc}\n")


if __name__ == "__main__":
    main()
