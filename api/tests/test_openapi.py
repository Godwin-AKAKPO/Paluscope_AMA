"""Garde-fous sur la documentation Swagger (/openapi.json).

Ces tests échouent si quelqu'un ajoute un champ sans description, une route sans
exemple, ou un code d'erreur absent du catalogue : la doc ne peut pas se dégrader
en silence.
"""

from __future__ import annotations

import pytest

from paluscope_api.core.errors import ERROR_CATALOG


@pytest.fixture(scope="module")
def spec(client) -> dict:
    return client.get("/openapi.json").json()


def _operations(spec: dict):
    for path, methods in spec["paths"].items():
        for method, op in methods.items():
            yield path, method, op


def test_every_schema_property_is_described(spec):
    """Chaque champ de chaque schéma de réponse a une description."""
    missing = []
    for name, schema in spec["components"]["schemas"].items():
        # Schémas générés par FastAPI lui-même (formulaires multipart, erreurs 422 natives).
        if name.startswith(("Body_", "HTTPValidationError", "ValidationError")):
            continue
        for prop, definition in schema.get("properties", {}).items():
            if "description" not in definition:
                missing.append(f"{name}.{prop}")
    assert missing == []


def test_every_operation_is_documented(spec):
    """Résumé, description, operationId lisible et exemple de réponse 200."""
    for path, method, op in _operations(spec):
        where = f"{method.upper()} {path}"
        assert op.get("summary"), where
        assert op.get("description"), where
        assert "_api_v1_" not in op["operationId"], where
        examples = op["responses"]["200"]["content"]["application/json"].get("examples")
        assert examples, f"{where} : pas d'exemple de réponse 200"


def test_operation_ids_are_unique(spec):
    ids = [op["operationId"] for _, _, op in _operations(spec)]
    assert len(ids) == len(set(ids))


def test_error_examples_match_catalog(spec):
    """Chaque exemple d'erreur affiché correspond à un code connu et au bon statut HTTP."""
    seen = 0
    for path, method, op in _operations(spec):
        for status, response in op["responses"].items():
            if status == "200":
                continue
            examples = response.get("content", {}).get("application/json", {}).get("examples", {})
            for code, example in examples.items():
                assert code in ERROR_CATALOG, f"{method} {path} : code inconnu {code}"
                assert str(ERROR_CATALOG[code]["status"]) == status
                assert example["value"]["error"]["code"] == code
                seen += 1
    assert seen > 0


def test_real_errors_use_documented_codes(client):
    """Une vraie erreur renvoyée par l'API utilise bien un code du catalogue."""
    response = client.get("/api/v1/models/modele-inexistant")
    assert response.status_code == 404
    assert response.json()["error"]["code"] in ERROR_CATALOG
