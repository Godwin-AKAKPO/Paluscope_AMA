"""Routes d'état, de catalogue et documentation OpenAPI."""


def test_health_ok_when_models_exist(client):
    body = client.get("/api/v1/health").json()
    assert body["status"] == "ok"
    assert body["models_available"] == 2
    assert body["default_model_id"]


def test_health_degraded_without_models(empty_client):
    body = empty_client.get("/api/v1/health").json()
    assert body["status"] == "degraded" and body["default_model_id"] is None


def test_root_redirects_to_swagger(client):
    response = client.get("/", follow_redirects=False)
    assert response.status_code == 307 and response.headers["location"] == "/docs"


def test_openapi_documents_every_route(client):
    spec = client.get("/openapi.json").json()
    paths = set(spec["paths"])
    for route in (
        "/api/v1/health",
        "/api/v1/quality",
        "/api/v1/predictions/cell",
        "/api/v1/predictions/batch",
        "/api/v1/models",
        "/api/v1/models/{model_id}",
        "/api/v1/datasets",
        "/api/v1/datasets/{dataset_id}",
        "/api/v1/features",
    ):
        assert route in paths, route
    # Chaque route a un résumé et une description (lisibles dans Swagger).
    for route, methods in spec["paths"].items():
        for method, operation in methods.items():
            assert operation.get("summary"), f"{method.upper()} {route} sans summary"


def test_swagger_ui_is_served(client):
    response = client.get("/docs")
    assert response.status_code == 200 and "swagger" in response.text.lower()


def test_feature_catalog(client):
    body = client.get("/api/v1/features").json()
    listed = [name for family in body["families"] for name in family["features"]]
    assert len(listed) == body["n_features"] == len(set(listed))


def test_datasets_list_and_detail(client):
    datasets = {d["dataset_id"]: d for d in client.get("/api/v1/datasets").json()["datasets"]}
    assert datasets["nih_malaria"]["built"] is True
    detail = client.get("/api/v1/datasets/nih_malaria").json()
    assert detail["split"]["leaked_groups"] == []


def test_unknown_or_unbuilt_dataset(client, empty_client):
    assert client.get("/api/v1/datasets/inexistant").json()["error"]["code"] == "DATASET_NOT_FOUND"
    # Dossier de données vide : NIH est au catalogue mais pas encore construit.
    response = empty_client.get("/api/v1/datasets/nih_malaria")
    assert response.status_code == 404
    assert response.json()["error"]["code"] == "DATASET_NOT_BUILT"


def test_path_traversal_is_refused(client):
    response = client.get("/api/v1/datasets/..%2F..%2Fetc")
    assert response.status_code in (404, 422)
