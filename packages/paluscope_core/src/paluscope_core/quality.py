"""Contrôle qualité technique d'une image (le "Quality Analyzer" du cahier des charges).

Toutes les mesures sont calculées UNIQUEMENT sur les pixels de la cellule
(masque fourni par `segmentation.segment_cell`), jamais sur le fond noir.

Mesures (gris dans [0, 1]) :
  sharpness        Variance du Laplacien sur l'INTÉRIEUR de la cellule.
                   Le Laplacien ∇²I = ∂²I/∂x² + ∂²I/∂y² réagit aux variations
                   brusques d'intensité (les détails). Image floue ⇒ peu de
                   détails ⇒ Laplacien proche de 0 partout ⇒ variance faible.
                   On exclut le contour de la cellule : le saut cellule/fond noir
                   produirait une "netteté" énorme sans rapport avec la mise au point.
  brightness       Moyenne du gris (luminosité globale de la cellule).
  contrast_rms     Écart-type du gris (contraste "RMS").
  contrast_michelson  (P99 − P1) / (P99 + P1). Version robuste de la formule de
                   Michelson (Imax − Imin)/(Imax + Imin) : les percentiles 1 et 99
                   remplacent le min et le max, trop sensibles à un seul pixel.
  pct_overexposed  % de pixels > 0.95 (zones "brûlées", information perdue).
  pct_underexposed % de pixels < 0.05 (zones bouchées, information perdue).

Statut final :
  ACCEPTABLE  aucune alerte ;
  WARNING     image exploitable mais au moins un indicateur est limite ;
  REJECTED    image inexploitable techniquement.

Règle déontologique : une image REJETÉE n'est PAS une image négative. On ne
peut simplement rien conclure sur elle.
"""

from __future__ import annotations

from dataclasses import asdict, dataclass, field
from enum import StrEnum

import cv2
import numpy as np

from .color import rgb_to_gray01
from .segmentation import CellSegmentation, segment_cell

OVEREXPOSED_LEVEL = 0.95
UNDEREXPOSED_LEVEL = 0.05


class QualityStatus(StrEnum):
    """Les trois niveaux de qualité. StrEnum ⇒ se sérialise directement en texte JSON."""

    ACCEPTABLE = "ACCEPTABLE"
    WARNING = "WARNING"
    REJECTED = "REJECTED"


@dataclass(frozen=True)
class QualityThresholds:
    """Seuils de décision. Calibrés sur le dataset NIH (voir docs/experiments/).

    Pour chaque indicateur : en dessous (ou au-dessus) du seuil "reject" ⇒ REJECTED,
    du seuil "warn" ⇒ WARNING.

    Calibration (échantillon de 800 cellules NIH) : netteté P1 ≈ 5.9, P50 ≈ 22 ;
    contraste RMS P1 ≈ 0.011, P50 ≈ 0.037 ; luminosité entre 0.46 et 0.73.
    Les seuils sont placés SOUS la plage normale, pour ne signaler que les
    anomalies. Piège évité : une cellule SAINE est naturellement uniforme
    (contraste faible). Un seuil de contraste trop haut signalerait surtout les
    cellules saines : le contrôle qualité deviendrait corrélé à l'étiquette, ce
    qui est un biais (le QC ne doit dépendre que de la prise de vue).
    """

    sharpness_reject: float = 2.0
    sharpness_warn: float = 4.0
    contrast_rms_reject: float = 0.005
    contrast_rms_warn: float = 0.009
    brightness_min_reject: float = 0.10
    brightness_min_warn: float = 0.25
    brightness_max_reject: float = 0.95
    brightness_max_warn: float = 0.88
    overexposed_pct_reject: float = 40.0
    overexposed_pct_warn: float = 10.0
    underexposed_pct_reject: float = 40.0
    underexposed_pct_warn: float = 10.0
    min_cell_pixels: int = 400  # ≈ 20×20 px : en dessous, trop peu d'information


@dataclass(frozen=True)
class QualityMetrics:
    """Valeurs brutes mesurées (voir docstring du module pour leur définition)."""

    width: int
    height: int
    cell_pixels: int
    cell_area_fraction: float
    segmentation_method: str
    segmentation_fallback: bool
    sharpness: float
    brightness: float
    contrast_rms: float
    contrast_michelson: float
    pct_overexposed: float
    pct_underexposed: float


@dataclass(frozen=True)
class QualityReport:
    """Résultat complet : mesures + statut + raisons lisibles par un humain."""

    status: QualityStatus
    reasons: list[str]
    metrics: QualityMetrics
    thresholds: QualityThresholds = field(default_factory=QualityThresholds)

    def to_dict(self) -> dict:
        return {
            "status": self.status.value,
            "reasons": list(self.reasons),
            "metrics": asdict(self.metrics),
        }


def compute_quality_metrics(rgb: np.ndarray, seg: CellSegmentation) -> QualityMetrics:
    """Calcule les indicateurs de qualité sur la cellule délimitée par `seg.mask`."""
    gray = rgb_to_gray01(rgb)
    mask = seg.mask
    values = gray[mask]

    # Intérieur pour la netteté : on enlève une bande de 3 pixels le long du contour.
    interior = cv2.erode(mask.astype(np.uint8), np.ones((7, 7), np.uint8)).astype(bool)
    if interior.sum() < 25:
        interior = mask
    # Laplacien calculé sur l'échelle 0–255 (convention habituelle de cette mesure).
    laplacian = cv2.Laplacian(gray * 255.0, cv2.CV_32F, ksize=1)
    sharpness = float(laplacian[interior].var())

    p1, p99 = np.percentile(values, [1, 99])
    michelson = float((p99 - p1) / (p99 + p1 + 1e-8))

    return QualityMetrics(
        width=int(rgb.shape[1]),
        height=int(rgb.shape[0]),
        cell_pixels=int(mask.sum()),
        cell_area_fraction=float(seg.area_fraction),
        segmentation_method=seg.method,
        segmentation_fallback=bool(seg.fallback),
        sharpness=sharpness,
        brightness=float(values.mean()),
        contrast_rms=float(values.std()),
        contrast_michelson=michelson,
        pct_overexposed=float((values > OVEREXPOSED_LEVEL).mean() * 100.0),
        pct_underexposed=float((values < UNDEREXPOSED_LEVEL).mean() * 100.0),
    )


def evaluate_quality(
    metrics: QualityMetrics, thresholds: QualityThresholds | None = None
) -> tuple[QualityStatus, list[str]]:
    """Applique les seuils et renvoie (statut, liste des raisons en français)."""
    t = thresholds or QualityThresholds()
    rejects: list[str] = []
    warnings: list[str] = []

    if metrics.cell_pixels < t.min_cell_pixels:
        rejects.append(f"Cellule trop petite ({metrics.cell_pixels} px < {t.min_cell_pixels} px).")

    # Netteté
    if metrics.sharpness < t.sharpness_reject:
        rejects.append(f"Image floue (netteté {metrics.sharpness:.1f} < {t.sharpness_reject}).")
    elif metrics.sharpness < t.sharpness_warn:
        warnings.append(f"Netteté limite ({metrics.sharpness:.1f} < {t.sharpness_warn}).")

    # Contraste
    if metrics.contrast_rms < t.contrast_rms_reject:
        rejects.append(f"Contraste quasi nul (RMS {metrics.contrast_rms:.3f}).")
    elif metrics.contrast_rms < t.contrast_rms_warn:
        warnings.append(f"Contraste faible (RMS {metrics.contrast_rms:.3f}).")

    # Luminosité globale
    if metrics.brightness < t.brightness_min_reject:
        rejects.append(f"Cellule beaucoup trop sombre (luminosité {metrics.brightness:.2f}).")
    elif metrics.brightness < t.brightness_min_warn:
        warnings.append(f"Cellule sombre (luminosité {metrics.brightness:.2f}).")
    if metrics.brightness > t.brightness_max_reject:
        rejects.append(f"Cellule beaucoup trop claire (luminosité {metrics.brightness:.2f}).")
    elif metrics.brightness > t.brightness_max_warn:
        warnings.append(f"Cellule très claire (luminosité {metrics.brightness:.2f}).")

    # Exposition (pixels saturés ou bouchés)
    if metrics.pct_overexposed > t.overexposed_pct_reject:
        rejects.append(f"Surexposition majeure ({metrics.pct_overexposed:.1f} % de pixels).")
    elif metrics.pct_overexposed > t.overexposed_pct_warn:
        warnings.append(f"Surexposition partielle ({metrics.pct_overexposed:.1f} % de pixels).")
    if metrics.pct_underexposed > t.underexposed_pct_reject:
        rejects.append(f"Sous-exposition majeure ({metrics.pct_underexposed:.1f} % de pixels).")
    elif metrics.pct_underexposed > t.underexposed_pct_warn:
        warnings.append(f"Sous-exposition partielle ({metrics.pct_underexposed:.1f} % de pixels).")

    # Segmentation ratée : on ne sait pas où est la cellule ⇒ mesures peu fiables.
    if metrics.segmentation_fallback:
        warnings.append("Cellule non isolée automatiquement : mesures faites sur l'image entière.")

    if rejects:
        return QualityStatus.REJECTED, rejects + warnings
    if warnings:
        return QualityStatus.WARNING, warnings
    return QualityStatus.ACCEPTABLE, []


def assess_quality(
    rgb: np.ndarray,
    seg: CellSegmentation | None = None,
    thresholds: QualityThresholds | None = None,
) -> QualityReport:
    """Point d'entrée : image RGB → rapport qualité complet.

    `seg` peut être fourni s'il a déjà été calculé (évite de segmenter deux fois).
    """
    seg = seg if seg is not None else segment_cell(rgb)
    metrics = compute_quality_metrics(rgb, seg)
    t = thresholds or QualityThresholds()
    status, reasons = evaluate_quality(metrics, t)
    return QualityReport(status=status, reasons=reasons, metrics=metrics, thresholds=t)
