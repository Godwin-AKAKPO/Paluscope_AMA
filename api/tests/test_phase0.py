"""Route /phase0/analyze : la démo de la Phase 0 rejouée par l'API."""

from __future__ import annotations

import io

import numpy as np
from PIL import Image


def _cell_png() -> bytes:
    """Une cellule rose sur fond noir, avec une tache magenta au centre."""
    img = np.zeros((80, 80, 3), np.uint8)
    yy, xx = np.mgrid[0:80, 0:80]
    img[(yy - 40) ** 2 + (xx - 40) ** 2 < 30**2] = (225, 160, 170)
    img[(yy - 40) ** 2 + (xx - 45) ** 2 < 4**2] = (140, 40, 160)
    buf = io.BytesIO()
    Image.fromarray(img).save(buf, format="PNG")
    return buf.getvalue()


def test_phase0_analyze_returns_stages_and_report(client):
    r = client.post(
        "/api/v1/phase0/analyze",
        files={"file": ("cellule.png", _cell_png(), "image/png")},
        data={"threshold": "0.3"},
    )
    assert r.status_code == 200
    body = r.json()
    assert body["shape"] == [80, 80, 3]
    assert body["threshold_manual"] == 0.3
    assert set(body["images"]) == {
        "rgb", "gray", "manual", "otsu", "hue", "saturation", "value", "cell", "color", "mask", "overlay"
    }
    assert all(v.startswith("data:image/png;base64,") for v in body["images"].values())
    assert len(body["histogram"]["counts"]) == 64
    assert sum(body["histogram"]["counts"]) == 80 * 80
    assert body["report"]["candidates"]["n_candidates"] == 1
    assert len(body["report"]["interpretations"]) == 8


def test_phase0_rejects_non_image(client):
    r = client.post("/api/v1/phase0/analyze", files={"file": ("x.png", b"texte", "image/png")})
    assert r.status_code == 415
    assert r.json()["error"]["code"] == "UNSUPPORTED_IMAGE"
