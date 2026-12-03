"""Lecture des images : formats, conversions et fichiers invalides."""

import io

import numpy as np
import pytest
from PIL import Image

from paluscope_core.io import ImageLoadError, load_image_rgb, sha256_bytes
from paluscope_core.synthetic import to_png_bytes


def _encode(array: np.ndarray, mode: str, fmt: str = "PNG") -> bytes:
    buffer = io.BytesIO()
    Image.fromarray(array, mode=mode).save(buffer, format=fmt)
    return buffer.getvalue()


def test_png_rgb_is_returned_unchanged(healthy_cell):
    rgb = load_image_rgb(to_png_bytes(healthy_cell))
    assert rgb.dtype == np.uint8 and rgb.shape == healthy_cell.shape
    assert np.array_equal(rgb, healthy_cell)  # PNG = compression sans perte


def test_grayscale_is_expanded_to_three_channels():
    gray = np.arange(100, dtype=np.uint8).reshape(10, 10)
    rgb = load_image_rgb(_encode(gray, "L"))
    assert rgb.shape == (10, 10, 3)
    assert np.array_equal(rgb[..., 0], gray) and np.array_equal(rgb[..., 2], gray)


def test_transparency_is_composited_on_black():
    rgba = np.zeros((4, 4, 4), dtype=np.uint8)
    rgba[..., :3] = 200
    rgba[0, 0, 3] = 255  # un seul pixel opaque, le reste transparent
    rgb = load_image_rgb(_encode(rgba, "RGBA"))
    assert rgb[0, 0].tolist() == [200, 200, 200]
    assert rgb[1, 1].tolist() == [0, 0, 0]  # transparent → fond noir (convention NIH)


@pytest.mark.parametrize("payload", [b"", b"pas une image", b"\x89PNG\r\n\x1a\n tronque"])
def test_invalid_bytes_raise_image_load_error(payload):
    with pytest.raises(ImageLoadError):
        load_image_rgb(payload)


def test_sha256_is_deterministic_and_content_sensitive():
    assert sha256_bytes(b"abc") == sha256_bytes(b"abc")
    assert sha256_bytes(b"abc") != sha256_bytes(b"abd")
    assert len(sha256_bytes(b"abc")) == 64
