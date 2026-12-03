"""Segmentation de la cellule, détection de chromatine et contrôle qualité."""

import cv2
import numpy as np

from paluscope_core.quality import QualityStatus, assess_quality
from paluscope_core.segmentation import detect_chromatin, segment_cell


def test_black_background_cell_is_segmented(healthy_cell):
    seg = segment_cell(healthy_cell)
    assert seg.method == "black_background" and not seg.fallback
    # Le masque doit couvrir exactement les pixels non noirs (une seule cellule).
    non_black = healthy_cell.max(axis=2) > 10
    overlap = (seg.mask & non_black).sum() / non_black.sum()
    assert overlap > 0.98


def test_light_background_uses_otsu(healthy_cell):
    light = healthy_cell.copy()
    light[healthy_cell.max(axis=2) == 0] = (235, 235, 235)  # fond clair au lieu de noir
    seg = segment_cell(light)
    assert seg.method == "otsu" and not seg.fallback


def test_empty_image_falls_back_to_full_image():
    seg = segment_cell(np.zeros((40, 40, 3), dtype=np.uint8))
    assert seg.fallback and seg.method == "full_image" and seg.mask.all()


def test_chromatin_found_only_in_parasitized_cell(healthy_cell, parasitized_cell):
    healthy = detect_chromatin(healthy_cell, segment_cell(healthy_cell).mask)
    infected = detect_chromatin(parasitized_cell, segment_cell(parasitized_cell).mask)
    assert healthy.n_blobs == 0
    assert infected.n_blobs >= 1
    assert infected.mask.sum() == infected.blob_areas.sum()


def test_normal_cell_is_acceptable(healthy_cell):
    report = assess_quality(healthy_cell)
    assert report.status == QualityStatus.ACCEPTABLE, report.reasons
    assert report.metrics.pct_underexposed == 0.0  # le fond noir n'est PAS compté


def test_uniform_cell_is_rejected():
    img = np.zeros((80, 80, 3), dtype=np.uint8)
    cv2.circle(img, (40, 40), 30, (200, 150, 170), thickness=-1)  # disque parfaitement plat
    report = assess_quality(img)
    assert report.status == QualityStatus.REJECTED
    assert any("floue" in r or "Contraste" in r for r in report.reasons)


def test_blur_lowers_sharpness(healthy_cell):
    blurred = cv2.GaussianBlur(healthy_cell, (9, 9), 3)
    sharp = assess_quality(healthy_cell).metrics.sharpness
    assert assess_quality(blurred).metrics.sharpness < sharp / 4
