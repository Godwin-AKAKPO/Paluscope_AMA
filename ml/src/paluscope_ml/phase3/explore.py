"""Volet A de la Phase 3 : explorer NIH sans étiquettes (points 1 à 3).

Commande :
    uv run paluscope-phase3-explore          (ou : make phase3-explore)

  Point 1  PCA des 78 features, regardée par classe puis par patient.
  Point 2  K-Means sur les cellules, clustering hiérarchique sur les patients,
           DBSCAN sur les cellules ; groupes comparés aux classes et aux patients.
  Point 3  liste et planche des images atypiques, à examiner À L'ŒIL.

Les étiquettes ne servent JAMAIS à former les axes ou les groupes : on les
ressort seulement après, pour lire le résultat.

Standardisation, PCA et DBSCAN sont ajustés sur la partition d'entraînement.
Les cellules de test y sont seulement projetées, pour savoir si les erreurs du
champion de la Phase 2 sont souvent des cellules atypiques. Rien n'est réglé
à partir du test.
"""

from __future__ import annotations

import argparse
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd
from scipy.cluster.hierarchy import fcluster, linkage
from sklearn.cluster import DBSCAN, KMeans
from sklearn.decomposition import PCA
from sklearn.metrics import adjusted_rand_score, silhouette_score
from sklearn.neighbors import NearestNeighbors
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
from . import figures
from .structure import eta_squared, knee_value, uncertainty_coefficient

DEFAULT_CONFIG = "ml/configs/phase3.yaml"


# -----------------------------------------------------------------------------
# Point 1 — PCA
# -----------------------------------------------------------------------------
def pca_axes_table(
    pca: PCA, Z: np.ndarray, y: np.ndarray, patients: np.ndarray, names: list[str], n_axes: int = 6
) -> pd.DataFrame:
    """Pour chaque axe : information portée, facteurs explicatifs, features dominantes."""
    healthy = y == 0
    rows = []
    for i in range(min(n_axes, Z.shape[1])):
        weights = pca.components_[i]
        top = np.argsort(-np.abs(weights))[:6]
        rows.append(
            {
                "axis": i + 1,
                "variance_ratio": float(pca.explained_variance_ratio_[i]),
                "eta2_label": eta_squared(Z[:, i], y),
                "eta2_patient": eta_squared(Z[:, i], patients),
                "eta2_patient_healthy": eta_squared(Z[healthy, i], patients[healthy]),
                "top_features": ", ".join(f"{names[j]} ({weights[j]:+.2f})" for j in top),
            }
        )
    return pd.DataFrame(rows)


# -----------------------------------------------------------------------------
# Point 2 — Trois clusterings
# -----------------------------------------------------------------------------
def describe_clusters(clusters: np.ndarray, y: np.ndarray, patients: np.ndarray) -> dict[str, Any]:
    """Ressort les étiquettes cachées et mesure ce que les groupes suivent."""
    healthy = y == 0
    return {
        "sizes": {int(k): int((clusters == k).sum()) for k in np.unique(clusters)},
        "positive_rate": {int(k): float(y[clusters == k].mean()) for k in np.unique(clusters)},
        "ari_label": float(adjusted_rand_score(y, clusters)),
        "u_label": uncertainty_coefficient(clusters, y),
        "u_patient": uncertainty_coefficient(clusters, patients),
        "u_patient_healthy": uncertainty_coefficient(clusters[healthy], patients[healthy]),
    }


def run_kmeans(
    Z: np.ndarray, y: np.ndarray, patients: np.ndarray, cfg: dict, seed: int
) -> tuple[list[dict], dict[int, np.ndarray]]:
    sample = np.random.default_rng(seed).permutation(len(Z))[: int(cfg["silhouette_sample"])]
    results, labels = [], {}
    for k in cfg["k_values"]:
        labels[k] = KMeans(k, n_init=10, random_state=seed).fit_predict(Z)
        results.append(
            {
                "k": k,
                "silhouette": float(silhouette_score(Z[sample], labels[k][sample])),
                **describe_clusters(labels[k], y, patients),
            }
        )
    return results, labels


def run_hierarchical(
    Z: np.ndarray, y: np.ndarray, patients: np.ndarray, cfg: dict
) -> tuple[dict[str, Any], np.ndarray, list[str], float]:
    """Arbre des PATIENTS, chacun résumé par la moyenne de ses cellules saines.

    Prendre toutes les cellules regrouperait surtout les patients selon leur
    proportion de cellules parasitées ; on cherche ici l'effet de la lame.
    """
    healthy = pd.DataFrame(Z[y == 0]).assign(patient=patients[y == 0])
    groups = healthy.groupby("patient")
    counts = groups.size()
    means = groups.mean()[counts >= int(cfg["min_healthy_cells"])]
    names = [str(n) for n in means.index]
    links = linkage(means.to_numpy(), method="ward")
    scores = {
        int(k): float(silhouette_score(means, fcluster(links, k, criterion="maxclust")))
        for k in cfg["k_values"]
        if k < len(names)
    }
    best = max(scores, key=scores.get)
    clusters = fcluster(links, best, criterion="maxclust")
    infected = {str(p): bool(y[patients == p].any()) for p in names}
    status = np.array([infected[n] for n in names])
    # Hauteur de coupe qui donne exactement `best` groupes : entre deux fusions.
    cut = float((links[-best, 2] + links[-(best - 1), 2]) / 2)
    report = {
        "n_patients": len(names),
        "silhouette_by_k": scores,
        "k": best,
        "clusters": {
            int(c): {
                "n_patients": int((clusters == c).sum()),
                "n_infected": int(status[clusters == c].sum()),
                "patients": [n for n, k in zip(names, clusters, strict=True) if k == c],
            }
            for c in np.unique(clusters)
        },
        "u_infected_status": uncertainty_coefficient(clusters, status),
    }
    return report, links, names, cut


def run_dbscan(
    Z: np.ndarray, y: np.ndarray, patients: np.ndarray, cfg: dict
) -> tuple[dict[str, Any], np.ndarray, np.ndarray, np.ndarray]:
    """DBSCAN ; la distance eps est lue au coude de la courbe des k-distances."""
    m = int(cfg["min_samples"])
    # La cellule est sa propre voisine (distance 0), comme DBSCAN la compte.
    distances = np.sort(NearestNeighbors(n_neighbors=m).fit(Z).kneighbors(Z)[0][:, -1])
    eps = knee_value(distances)
    runs, noise, core = [], np.zeros(len(Z), dtype=bool), np.arange(len(Z))
    for factor in sorted({*cfg["eps_factors"], 1.0}):
        model = DBSCAN(eps=eps * factor, min_samples=m, n_jobs=-1).fit(Z)
        labels = model.labels_
        isolated = labels == -1
        sizes = np.sort(np.bincount(labels[~isolated]))[::-1] if (~isolated).any() else []
        runs.append(
            {
                "eps": eps * factor,
                "factor": factor,
                "n_clusters": len(sizes),
                "largest_clusters": [int(s) for s in sizes[:5]],
                "n_noise": int(isolated.sum()),
                "noise_positive_rate": float(y[isolated].mean()) if isolated.any() else None,
                "noise_patients": int(len(np.unique(patients[isolated]))),
            }
        )
        if factor == 1.0:
            noise, core = isolated, model.core_sample_indices_
    return {"min_samples": m, "eps_knee": eps, "runs": runs}, noise, core, distances


# -----------------------------------------------------------------------------
# Point 3 — Images atypiques
# -----------------------------------------------------------------------------
def hint(row: pd.Series, bounds: dict[str, tuple[float, float]]) -> str:
    """Indice mesurable pour guider l'œil. Ce n'est PAS un verdict."""
    found = []
    if row["qc_status"] != "ACCEPTABLE":
        found.append("alerte qualité")
    for column, low_text, high_text in (
        ("qc_sharpness", "peu nette", None),
        ("qc_brightness", "sombre", "très claire"),
        ("geom_area", "petite", "grande"),
        ("geom_solidity", "contour creusé", None),
        ("chrom_area_ratio", None, "très tachée"),
    ):
        low, high = bounds[column]
        if low_text and row[column] < low:
            found.append(low_text)
        elif high_text and row[column] > high:
            found.append(high_text)
    return ", ".join(found[:2]) or "à regarder"


HINT_COLUMNS = ("qc_sharpness", "qc_brightness", "geom_area", "geom_solidity", "chrom_area_ratio")


def pca_distance(Z: np.ndarray, pca: PCA) -> np.ndarray:
    """Distance au centre du nuage, chaque axe étant ramené à la même échelle (Mahalanobis)."""
    return np.sqrt((Z**2 / pca.explained_variance_[: Z.shape[1]]).sum(axis=1))


def errors_vs_atypical(
    test: pd.DataFrame, atypical: np.ndarray, names: list[str], artifacts_dir: str
) -> dict[str, Any] | None:
    """Les erreurs du champion sont-elles plus souvent des cellules atypiques ?"""
    champion = model_store.get_champion(artifacts_dir)
    if champion is None:
        return None
    model_id = champion["model_id"]
    card = model_store.load_card(artifacts_dir, model_id)
    model = model_store.load_model(artifacts_dir, model_id)
    scores = model.predict_proba(test[names].to_numpy(dtype=np.float64))[:, 1]
    predicted = scores >= card["threshold"]["value"]
    y = test["label"].to_numpy() == 1
    groups = {
        "vrais positifs": predicted & y,
        "parasites manqués": ~predicted & y,
        "vrais négatifs": ~predicted & ~y,
        "fausses alertes": predicted & ~y,
    }
    return {
        "model_id": model_id,
        "groups": {
            name: {
                "n": int(rows.sum()),
                "n_atypical": int(atypical[rows].sum()),
                "atypical_rate": float(atypical[rows].mean()) if rows.any() else None,
            }
            for name, rows in groups.items()
        },
    }


# -----------------------------------------------------------------------------
# Orchestration
# -----------------------------------------------------------------------------
def explore(config: dict[str, Any]) -> dict[str, Any]:
    seed = int(config["seed"])
    directory = resolve_path(config["dataset_dir"])
    manifest = read_json(directory / "manifest.json")
    names: list[str] = list(manifest["feature_names"])
    df = pd.read_parquet(directory / manifest["files"]["features"])
    train = df[df["split"] == "train"].reset_index(drop=True)
    test = df[df["split"] == "test"].reset_index(drop=True)
    y = train["label"].to_numpy(dtype=int)
    patients = train["patient_id"].to_numpy(dtype=str)
    out = resolve_path(config["output_dir"])
    out.mkdir(parents=True, exist_ok=True)

    # --- Point 1 -------------------------------------------------------------
    print(f"[phase 3] point 1 : PCA sur {len(train)} cellules d'entraînement")
    scaler = StandardScaler().fit(train[names].to_numpy(dtype=np.float64))
    X = scaler.transform(train[names].to_numpy(dtype=np.float64))
    pca = PCA(random_state=seed).fit(X)
    Z_all = pca.transform(X)
    kept = float(config["pca"]["variance_kept"])
    n_kept = int(np.searchsorted(np.cumsum(pca.explained_variance_ratio_), kept) + 1)
    n_kept = min(n_kept, Z_all.shape[1])
    Z = Z_all[:, :n_kept]
    axes_table = pca_axes_table(pca, Z_all, y, patients, names)
    axes_table.to_csv(out / "pca_axes.csv", index=False)
    # Patients tirés au hasard : choisir les plus « jolis » fausserait la lecture.
    unique = np.unique(patients)
    n_shown = min(int(config["pca"]["patients_shown"]), len(unique))
    shown = sorted(np.random.default_rng(seed).choice(unique, n_shown, replace=False).tolist())
    ratios = pca.explained_variance_ratio_
    figures.pca_by_class_and_patient(
        Z_all, y, patients, shown, ratios, out / "1_pca_classe_patient.png", seed
    )
    figures.factor_bars(axes_table, out / "1_pca_facteurs.png")

    # --- Point 2 -------------------------------------------------------------
    print(f"[phase 3] point 2 : trois clusterings sur {n_kept} axes")
    kmeans, km_labels = run_kmeans(Z, y, patients, config["kmeans"], seed)
    first = kmeans[0]
    figures.kmeans_clusters(
        Z_all, km_labels[first["k"]], first["positive_rate"], ratios, out / "2_kmeans.png"
    )
    hierarchical, links, patient_names, cut = run_hierarchical(
        Z, y, patients, config["hierarchical"]
    )
    infected = {p: bool(y[patients == p].any()) for p in patient_names}
    figures.patient_dendrogram(
        links, patient_names, infected, cut, out / "2_hierarchique_patients.png"
    )
    dbscan, noise, core, distances = run_dbscan(Z, y, patients, config["dbscan"])
    figures.k_distance(
        distances, dbscan["eps_knee"], dbscan["min_samples"], out / "2_dbscan_coude.png"
    )

    # --- Point 3 -------------------------------------------------------------
    print("[phase 3] point 3 : images atypiques")
    acfg = config["atypical"]
    distance = pca_distance(Z, pca)
    limit = float(np.quantile(distance, float(acfg["distance_quantile"])))
    far = distance > limit
    atypical = noise | far
    bounds = {c: tuple(train[c].quantile([0.01, 0.99])) for c in HINT_COLUMNS}
    listing = train.loc[atypical, ["image_id", "filepath", "patient_id", "label"]].copy()
    listing["pca_distance"] = distance[atypical].round(2)
    listing["dbscan_isolated"] = noise[atypical]
    listing["pca_far"] = far[atypical]
    listing["hint"] = [hint(r, bounds) for _, r in train[atypical].iterrows()]
    listing = listing.sort_values("pca_distance", ascending=False)
    listing.insert(0, "rank", range(1, len(listing) + 1))
    # Colonnes vides : c'est l'équipe qui tranche, image par image.
    listing["type_observe"] = ""
    listing["commentaire"] = ""
    review = out / "3_atypiques_a_examiner.csv"
    if review.exists():  # ne jamais écraser un examen déjà commencé
        previous = pd.read_csv(review, dtype=str, keep_default_na=False).set_index("image_id")
        for column in ("type_observe", "commentaire"):
            listing[column] = listing["image_id"].map(previous[column]).fillna("")
    listing.to_csv(review, index=False)
    figures.image_board(listing.head(int(acfg["board_size"])), out / "3_planche_atypiques.png")

    # Même critère que DBSCAN appliqué au test : une cellule est isolée si aucun point
    # « cœur » de l'entraînement ne se trouve à moins de eps.
    Z_test = pca.transform(scaler.transform(test[names].to_numpy(dtype=np.float64)))[:, :n_kept]
    nearest_core = NearestNeighbors(n_neighbors=1).fit(Z[core]).kneighbors(Z_test)[0][:, 0]
    test_atypical = (nearest_core > dbscan["eps_knee"]) | (pca_distance(Z_test, pca) > limit)
    errors = errors_vs_atypical(test, test_atypical, names, config["artifacts_dir"])

    report = {
        "created_at_utc": utc_now_iso(),
        "dataset": manifest["dataset_id"],
        "feature_version": manifest["feature_version"],
        "n_cells": len(train),
        "n_patients": int(len(unique)),
        "pca": {
            "n_axes_kept": n_kept,
            "variance_kept": float(np.cumsum(ratios)[n_kept - 1]),
            "axes": axes_table.to_dict("records"),
            "patients_shown": shown,
        },
        "kmeans": kmeans,
        "hierarchical": hierarchical,
        "dbscan": dbscan,
        "atypical": {
            "n_dbscan": int(noise.sum()),
            "n_pca_far": int(far.sum()),
            "n_total": int(atypical.sum()),
            "positive_rate": float(y[atypical].mean()) if atypical.any() else None,
            "n_flagged_by_qc": int((train.loc[atypical, "qc_status"] != "ACCEPTABLE").sum()),
            "test_errors": errors,
        },
        "config": config,
        "environment": environment_versions(),
    }
    write_json(out / "report.json", report)
    print(f"[phase 3] terminé → {out}")
    return report


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(description="Phase 3, volet A : explorer NIH sans étiquettes.")
    parser.add_argument("--config", default=DEFAULT_CONFIG, help="fichier YAML de configuration")
    parser.add_argument("--output-dir", type=Path, default=None, help="remplace output_dir")
    args = parser.parse_args(argv)
    config = load_yaml(args.config)["explore"]
    if args.output_dir:
        config["output_dir"] = str(args.output_dir)
    explore(config)


if __name__ == "__main__":
    main()
