"""Figures du volet A de la Phase 3 (aucun calcul scientifique ici)."""

from __future__ import annotations

from pathlib import Path

import matplotlib

matplotlib.use("Agg")  # écrit des fichiers, sans ouvrir de fenêtre

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from scipy.cluster.hierarchy import dendrogram

from paluscope_core.io import load_image_rgb

HEALTHY, PARASITIZED, INK = "#3B6FA0", "#9E1B32", "#141414"


def _save(fig: plt.Figure, path: Path) -> None:
    fig.savefig(path, dpi=150, bbox_inches="tight", facecolor="white")
    plt.close(fig)


def _axis_labels(ax: plt.Axes, ratios: np.ndarray) -> None:
    ax.set_xlabel(f"Axe 1 ({ratios[0]:.0%} de l'information)")
    ax.set_ylabel(f"Axe 2 ({ratios[1]:.0%} de l'information)")


def pca_by_class_and_patient(
    Z: np.ndarray,
    y: np.ndarray,
    patients: np.ndarray,
    shown: list[str],
    ratios: np.ndarray,
    path: Path,
    seed: int,
) -> None:
    """Le même nuage deux fois : colorié par classe, puis par patient."""
    # Ordre mélangé : sinon la dernière classe dessinée cacherait l'autre.
    order = np.random.default_rng(seed).permutation(len(Z))
    fig, axes = plt.subplots(1, 2, figsize=(14, 6), sharex=True, sharey=True)
    colors = np.where(y == 1, PARASITIZED, HEALTHY)
    axes[0].scatter(Z[order, 0], Z[order, 1], c=colors[order], s=3, alpha=0.35, linewidths=0)
    for color, name in ((PARASITIZED, "parasitée"), (HEALTHY, "saine")):
        axes[0].scatter([], [], c=color, s=25, label=name)
    axes[0].set_title("Par classe")
    axes[1].scatter(Z[:, 0], Z[:, 1], c="#DDDDDD", s=2, linewidths=0)
    palette = plt.get_cmap("tab10")
    for i, patient in enumerate(shown):
        rows = patients == patient
        axes[1].scatter(
            Z[rows, 0], Z[rows, 1], color=palette(i % 10), s=7, alpha=0.7, linewidths=0,
            label=patient,
        )  # fmt: skip
    axes[1].set_title(f"Par patient ({len(shown)} patients coloriés, les autres en gris)")
    for ax in axes:
        _axis_labels(ax, ratios)
        ax.legend(markerscale=1.5, fontsize=8, frameon=False)
    _save(fig, path)


def factor_bars(axes_table: pd.DataFrame, path: Path) -> None:
    """Part de chaque axe expliquée par la classe et par le patient."""
    x = np.arange(len(axes_table))
    fig, ax = plt.subplots(figsize=(10, 4.5))
    series = [
        ("eta2_label", "classe (parasitée / saine)", PARASITIZED),
        ("eta2_patient", "patient, toutes cellules", "#B9B2A8"),
        ("eta2_patient_healthy", "patient, cellules saines seulement", HEALTHY),
    ]
    for i, (column, label, color) in enumerate(series):
        ax.bar(x + (i - 1) * 0.27, axes_table[column], 0.26, label=label, color=color)
    ax.set_xticks(x, [f"Axe {a}\n({r:.0%})" for a, r in zip(
        axes_table["axis"], axes_table["variance_ratio"], strict=True)])  # fmt: skip
    ax.set_ylim(0, 1)
    ax.set_ylabel("part de l'axe expliquée (η²)")
    ax.legend(frameon=False)
    ax.spines[["top", "right"]].set_visible(False)
    _save(fig, path)


def kmeans_clusters(
    Z: np.ndarray, clusters: np.ndarray, positive_rate: dict[int, float], ratios, path: Path
) -> None:
    fig, ax = plt.subplots(figsize=(7.5, 6))
    palette = plt.get_cmap("Set2")
    for k, rate in positive_rate.items():
        rows = clusters == k
        ax.scatter(
            Z[rows, 0], Z[rows, 1], color=palette(k % 8), s=3, alpha=0.5, linewidths=0,
            label=f"groupe {k + 1} : {rate:.0%} parasitées (n = {rows.sum()})",
        )  # fmt: skip
    _axis_labels(ax, ratios)
    ax.legend(markerscale=4, fontsize=9, frameon=False)
    _save(fig, path)


def patient_dendrogram(
    links: np.ndarray, names: list[str], infected: dict[str, bool], cut: float, path: Path
) -> None:
    fig, ax = plt.subplots(figsize=(18, 6))
    dendrogram(links, labels=names, color_threshold=cut, leaf_font_size=6, ax=ax)
    ax.axhline(cut, color=INK, lw=0.8, ls="--")
    for tick in ax.get_xticklabels():
        tick.set_color(PARASITIZED if infected[tick.get_text()] else HEALTHY)
    ax.set_ylabel("distance de fusion (Ward)")
    ax.set_title("Patients regroupés par leurs cellules saines — nom rouge : infecté, bleu : sain")
    ax.spines[["top", "right"]].set_visible(False)
    _save(fig, path)


def k_distance(sorted_distances: np.ndarray, eps: float, min_samples: int, path: Path) -> None:
    fig, ax = plt.subplots(figsize=(7, 4))
    ax.plot(sorted_distances, color=INK)
    ax.axhline(eps, color=PARASITIZED, ls="--", label=f"coude : eps = {eps:.2f}")
    ax.set_xlabel("cellules, triées")
    ax.set_ylabel(f"distance au {min_samples}ᵉ voisin")
    ax.legend(frameon=False)
    ax.spines[["top", "right"]].set_visible(False)
    _save(fig, path)


def image_board(rows: pd.DataFrame, path: Path, columns: int = 8) -> None:
    """Planche des images atypiques, à examiner à l'œil."""
    n_lines = max(1, int(np.ceil(len(rows) / columns)))
    fig, axes = plt.subplots(n_lines, columns, figsize=(columns * 1.9, n_lines * 2.25))
    axes = np.atleast_1d(axes).ravel()
    for ax in axes:
        ax.axis("off")
    for ax, (_, row) in zip(axes, rows.iterrows(), strict=False):
        ax.imshow(load_image_rgb(Path(row["filepath"]).read_bytes()))
        kind = "parasitée" if row["label"] == 1 else "saine"
        ax.set_title(
            f"n° {row['rank']} · {kind}\n{row['hint']}", fontsize=6.5,
            color=PARASITIZED if row["label"] == 1 else HEALTHY,
        )  # fmt: skip
    _save(fig, path)


# -----------------------------------------------------------------------------
# Volet B
# -----------------------------------------------------------------------------
def segmentation_check(paths: list[Path], cells: pd.DataFrame, path: Path) -> None:
    """Photos avec le cadre de chaque cellule gardée : rouge = parasitée, bleu = saine."""
    fig, axes = plt.subplots(2, 3, figsize=(18, 12))
    for ax in axes.ravel():
        ax.axis("off")
    for ax, photo in zip(axes.ravel(), paths, strict=False):
        ax.imshow(load_image_rgb(photo.read_bytes()))
        for _, c in cells[cells["field_id"] == photo.stem].iterrows():
            color = PARASITIZED if c["label"] == 1 else HEALTHY
            ax.add_patch(
                plt.Rectangle(
                    (c["x0"], c["y0"]), c["x1"] - c["x0"], c["y1"] - c["y0"],
                    fill=False, ec=color, lw=1.2,
                )
            )  # fmt: skip
        ax.set_title(photo.stem, fontsize=8)
    _save(fig, path)


def drift_quadrant(table: pd.DataFrame, path: Path) -> None:
    """Dérive (horizontal) contre importance (vertical) : en haut à droite, danger."""
    fig, ax = plt.subplots(figsize=(9, 6))
    ax.scatter(table["ks"], table["importance"], color=INK, s=18)
    for _, r in table.nlargest(8, "danger").iterrows():
        ax.annotate(r["feature"], (r["ks"], r["importance"]), fontsize=8, color=PARASITIZED)
    ax.set_xlim(0, 1)
    ax.set_yscale("symlog", linthresh=1e-3)
    ax.set_xlabel("dérive (0 = identique, 1 = totalement séparé)")
    ax.set_ylabel("importance dans la forêt aléatoire")
    ax.spines[["top", "right"]].set_visible(False)
    _save(fig, path)


def domains(Z: np.ndarray, domain: np.ndarray, ratios: np.ndarray, path: Path) -> None:
    fig, ax = plt.subplots(figsize=(7.5, 6))
    for name, color in zip(np.unique(domain), (HEALTHY, "#D08A2E"), strict=False):
        rows = domain == name
        ax.scatter(Z[rows, 0], Z[rows, 1], s=4, alpha=0.4, linewidths=0, color=color, label=name)
    _axis_labels(ax, ratios)
    ax.legend(markerscale=4, frameon=False)
    _save(fig, path)


def score_bars(results: dict[str, dict[str, float]], path: Path) -> None:
    fig, ax = plt.subplots(figsize=(10, 4.5))
    for i, ((name, scores), color) in enumerate(
        zip(results.items(), (INK, PARASITIZED, HEALTHY), strict=True)
    ):
        x = np.arange(len(scores)) + (i - 1) * 0.27
        bars = ax.bar(x, list(scores.values()), 0.26, label=name, color=color)
        ax.bar_label(bars, fmt="%.2f", fontsize=8)
    names = ("sensibilité", "spécificité", "précision", "F1", "ROC-AUC")
    ax.set_xticks(range(len(names)), names)
    ax.set_ylim(0, 1.18)
    ax.legend(frameon=False, ncols=3, loc="upper center")
    ax.spines[["top", "right"]].set_visible(False)
    _save(fig, path)


def error_board(rows: pd.DataFrame, path: Path, columns: int = 8) -> None:
    """Cellules mal classées, découpées dans la photo d'origine (avec leur voisinage)."""
    n_lines = int(np.ceil(len(rows) / columns))
    fig, axes = plt.subplots(n_lines, columns, figsize=(columns * 1.9, n_lines * 2.2))
    axes = np.atleast_1d(axes).ravel()
    for ax in axes:
        ax.axis("off")
    cache: dict[str, np.ndarray] = {}
    for ax, (_, r) in zip(axes, rows.iterrows(), strict=False):
        if r["filepath"] not in cache:
            cache = {r["filepath"]: load_image_rgb(Path(r["filepath"]).read_bytes())}
        m = (r["x1"] - r["x0"]) // 5
        photo = cache[r["filepath"]]
        ax.imshow(photo[max(r["y0"] - m, 0) : r["y1"] + m, max(r["x0"] - m, 0) : r["x1"] + m])
        color = PARASITIZED if r["outcome"] == "parasite manqué" else HEALTHY
        ax.set_title(f"{r['outcome']}\nscore {r['score']:.2f}", fontsize=7, color=color)
    _save(fig, path)
