"""Route /phase3/segment : le découpage d'une photo de frottis."""

from __future__ import annotations

import cv2
import numpy as np

from paluscope_core.synthetic import to_png_bytes

URL = "/api/v1/phase3/segment"


def smear(centers) -> bytes:
    photo = np.full((500, 700, 3), (225, 215, 220), np.uint8)
    for center in centers:
        cv2.circle(photo, center, 40, (190, 130, 150), -1)
    return to_png_bytes(photo)


def test_segment_keeps_whole_cells_and_explains_rejections(client):
    centers = [(120, 120), (300, 120), (480, 120), (120, 320), (300, 320), (480, 320), (699, 250)]
    r = client.post(URL, files={"file": ("frottis.png", smear(centers), "image/png")})
    assert r.status_code == 200
    body = r.json()
    assert body["n_kept"] == 6 and body["usable"] is True
    assert body["rejected"] == {"coupée par le bord": 1}
    assert len(body["regions"]) == 7
    for region in body["regions"]:
        assert (region["crop"] is not None) == (region["status"] == "gardée")
        points = np.array(region["contour"])
        assert len(points) >= 3
        assert points.min() >= 0 and (points <= [body["width"], body["height"]]).all()


def test_segment_accepts_a_photo_without_cells(client):
    r = client.post(URL, files={"file": ("vide.png", smear([]), "image/png")})
    assert r.status_code == 200
    assert r.json()["n_kept"] == 0 and r.json()["usable"] is False
    assert r.json()["median_diameter"] is None


def test_segment_rejects_non_image(client):
    r = client.post(URL, files={"file": ("x.png", b"texte", "image/png")})
    assert r.status_code == 415
