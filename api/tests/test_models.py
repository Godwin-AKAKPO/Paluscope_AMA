"""Routes de consultation des modèles."""


def test_list_models_sorted_with_one_champion(client):
    body = client.get("/api/v1/models").json()
    models = body["models"]
    assert len(models) == 2
    assert sum(m["is_champion"] for m in models) == 1
    aucs = [m["val_roc_auc"] for m in models]
    assert aucs == sorted(aucs, reverse=True)
    assert all(m["compatible"] for m in models)


def test_model_card_and_champion_alias(client):
    champion = client.get("/api/v1/models").json()["champion_model_id"]
    card = client.get("/api/v1/models/champion").json()
    assert card["model_id"] == champion and card["is_champion"]
    assert card["evaluation"]["test"]["metrics"]["roc_auc"] > 0


def test_unknown_model_returns_404(client):
    response = client.get("/api/v1/models/inconnu")
    assert response.status_code == 404
    assert response.json()["error"]["code"] == "MODEL_NOT_FOUND"


def test_reload_keeps_models(client):
    assert len(client.post("/api/v1/models/reload").json()["models"]) == 2
