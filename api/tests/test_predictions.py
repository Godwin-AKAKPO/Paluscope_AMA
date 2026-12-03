"""Routes de qualité et de prédiction."""

import io

import numpy as np
from PIL import Image


def _files(name: str, content: bytes, field: str = "file"):
    return {field: (name, content, "image/png")}


def test_quality_route(client, healthy_png):
    response = client.post("/api/v1/quality", files=_files("cell.png", healthy_png))
    assert response.status_code == 200
    body = response.json()
    assert body["quality"]["status"] == "ACCEPTABLE"
    assert len(body["sha256"]) == 64


def test_parasitized_cell_is_flagged(client, parasitized_png):
    body = client.post("/api/v1/predictions/cell", files=_files("p.png", parasitized_png)).json()
    assert body["prediction"]["decision"] == "PARASITE_SUSPECTE"
    assert body["prediction"]["probability_parasitized"] >= body["prediction"]["threshold"]
    assert body["chromatin"]["n_blobs"] >= 1
    assert body["features"] is None
    assert "diagnostic" in body["disclaimer"]


def test_healthy_cell_is_not_flagged(client, healthy_png):
    body = client.post("/api/v1/predictions/cell", files=_files("h.png", healthy_png)).json()
    assert body["prediction"]["decision"] == "AUCUN_PARASITE_DETECTE"


def test_include_features(client, healthy_png):
    body = client.post(
        "/api/v1/predictions/cell?include_features=true", files=_files("h.png", healthy_png)
    ).json()
    n_features = client.get("/api/v1/features").json()["n_features"]
    assert len(body["features"]) == n_features


def test_explicit_model_id(client, healthy_png):
    models = client.get("/api/v1/models").json()["models"]
    other = next(m["model_id"] for m in models if not m["is_champion"])
    body = client.post(
        f"/api/v1/predictions/cell?model_id={other}", files=_files("h.png", healthy_png)
    ).json()
    assert body["prediction"]["model"]["model_id"] == other


def test_rejected_quality_gives_no_probability(client):
    flat = np.zeros((80, 80, 3), dtype=np.uint8)
    flat[10:70, 10:70] = (200, 150, 170)  # carré parfaitement uniforme : inexploitable
    buffer = io.BytesIO()
    Image.fromarray(flat).save(buffer, format="PNG")
    body = client.post(
        "/api/v1/predictions/cell", files=_files("flat.png", buffer.getvalue())
    ).json()
    assert body["quality"]["status"] == "REJECTED"
    assert body["prediction"]["decision"] == "NON_INTERPRETABLE"
    assert body["prediction"]["probability_parasitized"] is None


def test_not_an_image_returns_415(client):
    response = client.post("/api/v1/predictions/cell", files=_files("x.png", b"hello"))
    assert response.status_code == 415
    assert response.json()["error"]["code"] == "UNSUPPORTED_IMAGE"


def test_empty_file_returns_400(client):
    response = client.post("/api/v1/quality", files=_files("x.png", b""))
    assert response.status_code == 400


def test_too_large_file_returns_413(client):
    response = client.post("/api/v1/quality", files=_files("big.png", b"0" * (1024 * 1024 + 1)))
    assert response.status_code == 413
    assert response.json()["error"]["code"] == "FILE_TOO_LARGE"


def test_missing_file_returns_422(client):
    response = client.post("/api/v1/predictions/cell")
    assert response.status_code == 422
    assert response.json()["error"]["code"] == "INVALID_REQUEST"


def test_invalid_model_id_pattern_returns_422(client, healthy_png):
    response = client.post(
        "/api/v1/predictions/cell?model_id=../../etc", files=_files("h.png", healthy_png)
    )
    assert response.status_code == 422


def test_no_model_returns_503(empty_client, healthy_png):
    response = empty_client.post("/api/v1/predictions/cell", files=_files("h.png", healthy_png))
    assert response.status_code == 503
    assert response.json()["error"]["code"] == "NO_MODEL_AVAILABLE"


def test_batch_mixes_results_and_errors(client, healthy_png, parasitized_png):
    files = [
        ("files", ("h.png", healthy_png, "image/png")),
        ("files", ("bad.png", b"nope", "image/png")),
        ("files", ("p.png", parasitized_png, "image/png")),
    ]
    body = client.post("/api/v1/predictions/batch", files=files).json()
    assert body["summary"] == {
        "n_images": 3,
        "n_errors": 1,
        "n_parasite_suspecte": 1,
        "n_aucun_parasite": 1,
        "n_non_interpretable": 0,
    }
    assert body["items"][1]["error"]["code"] == "UNSUPPORTED_IMAGE"


def test_batch_size_limit(client, healthy_png):
    files = [("files", (f"{i}.png", healthy_png, "image/png")) for i in range(6)]
    response = client.post("/api/v1/predictions/batch", files=files)
    assert response.status_code == 413
    assert response.json()["error"]["code"] == "BATCH_TOO_LARGE"
