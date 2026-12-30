"""Découpage d'une photo de frottis et normalisation des couleurs."""

import numpy as np
import pytest

from paluscope_core.fields import crop_cell, segment_field
from paluscope_core.segmentation import segment_cell
from paluscope_core.stain import reinhard, stain_stats

BACKGROUND, CELL = (235, 225, 225), (190, 140, 155)


def smear(centers, radius=40, size=(500, 700), seed=0):
    yy, xx = np.mgrid[: size[0], : size[1]]
    img = np.full((*size, 3), BACKGROUND, dtype=np.float32)
    for y, x in centers:
        img[(yy - y) ** 2 + (xx - x) ** 2 <= radius**2] = CELL
    img += np.random.default_rng(seed).normal(0, 2, img.shape)
    return np.clip(img, 0, 255).astype(np.uint8)


CENTERS = [(100, 100), (100, 300), (100, 500), (300, 100), (300, 300)]


def test_every_isolated_cell_is_found():
    seg = segment_field(smear(CENTERS))
    assert len(seg.kept) == 5
    assert seg.median_diameter == pytest.approx(80, rel=0.05)


def test_uneven_lighting_does_not_lose_cells():
    shade = np.linspace(0.65, 1.0, 700)[None, :, None]
    photo = (smear(CENTERS) * shade).astype(np.uint8)
    assert len(segment_field(photo).kept) == 5


def test_touching_cells_are_separated():
    seg = segment_field(smear([*CENTERS, (400, 500), (400, 575)]))
    assert len(seg.kept) == 7


def test_cell_cut_by_the_border_is_rejected_with_a_reason():
    seg = segment_field(smear([*CENTERS, (250, 5)]))
    assert len(seg.kept) == 5
    assert "coupée par le bord" in seg.rejection_counts


def test_empty_photo_gives_no_cell():
    assert segment_field(np.full((300, 300, 3), 230, dtype=np.uint8)).kept == ()


def test_crop_matches_nih_format_and_scale():
    photo = smear(CENTERS)
    seg = segment_field(photo)
    crop = crop_cell(photo, seg.labels, seg.kept[0], scale=120 / seg.median_diameter)
    cell = segment_cell(crop)
    assert cell.method == "black_background"
    assert (crop[0] == 0).all() and (crop[:, 0] == 0).all()
    assert 2 * np.sqrt(cell.mask.sum() / np.pi) == pytest.approx(120, rel=0.05)


def test_reinhard_moves_cell_colours_to_the_reference():
    photo = smear(CENTERS)
    mask = segment_field(photo).labels
    violet = np.clip(photo.astype(int) + [-30, -10, 25], 0, 255).astype(np.uint8)
    target = stain_stats(photo, mask)
    before = np.abs(np.subtract(stain_stats(violet, mask).center, target.center)).max()
    fixed = reinhard(violet, stain_stats(violet, mask), target)
    after = np.abs(np.subtract(stain_stats(fixed, mask).center, target.center)).max()
    assert before > 5
    assert after < 1


def test_reinhard_keeps_a_dark_spot_darker_than_its_cell():
    photo = smear(CENTERS)
    photo[95:106, 95:106] = (95, 45, 125)
    mask = segment_field(photo).labels
    stats = stain_stats(photo, mask)
    fixed = reinhard(photo, stats, stain_stats(smear(CENTERS), mask))
    assert fixed[100, 100].mean() < fixed[100, 120].mean() - 30


def test_parasites_do_not_change_the_colour_correction():
    """Les taches foncées ne doivent pas faire réduire le contraste de toute la photo."""
    clean = smear(CENTERS)
    infected = clean.copy()
    for y, x in CENTERS:
        infected[y - 9 : y + 10, x - 9 : x + 10] = (95, 45, 125)
    mask = segment_field(clean).labels
    a, b = stain_stats(clean, mask), stain_stats(infected, mask)
    assert np.allclose(a.center, b.center, atol=0.5)
    assert np.allclose(a.spread, b.spread, rtol=0.2)


def test_uneven_lighting_does_not_look_like_contrast():
    clean = smear(CENTERS)
    shaded = (clean * np.linspace(0.75, 1.0, 700)[None, :, None]).astype(np.uint8)
    labels = segment_field(clean).labels
    assert np.allclose(
        stain_stats(clean, labels).spread, stain_stats(shaded, labels).spread, rtol=0.35
    )


def test_pale_cells_survive_a_black_eyepiece_rim():
    """Frottis réels : cercle noir à bord flou autour du champ, globules pâles au centre."""
    h, w = 540, 960
    yy, xx = np.mgrid[:h, :w]
    photo = np.full((h, w, 3), (232, 224, 214), dtype=np.float32)
    centers = [(y, x) for y in (170, 270, 370) for x in (330, 430, 530, 630)]
    for y, x in centers:
        photo[(yy - y) ** 2 + (xx - x) ** 2 <= 20**2] = (215, 190, 195)
    distance = np.hypot(yy - h / 2, xx - w / 2)
    photo *= np.clip((330 - distance) / 12, 0, 1)[..., None]  # bord flou de 12 px
    seg = segment_field(photo.astype(np.uint8))
    assert len(seg.kept) == len(centers)
    assert abs(seg.median_diameter - 40) < 4
