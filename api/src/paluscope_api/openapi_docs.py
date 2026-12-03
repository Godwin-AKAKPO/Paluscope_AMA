"""Exemples de réponses affichés dans Swagger.

Les fichiers de `openapi_examples/` sont de VRAIES réponses de l'API, capturées le
2026-11-29 sur des images du dataset NIH avec les modèles du run
`run_20261129_135559` (les longues listes ont été raccourcies). Un exemple réel
apprend bien plus qu'un exemple générique ("string", 0) : on voit les ordres de
grandeur, les seuils, les messages.

Chaque fichier JSON a la forme attendue par OpenAPI :
    { "<nom>": { "summary": "<titre affiché>", "value": <réponse> }, ... }
Quand il y a plusieurs exemples, Swagger affiche une liste déroulante.
"""

from __future__ import annotations

import json
from functools import cache
from pathlib import Path
from typing import Any

EXAMPLES_DIR = Path(__file__).parent / "openapi_examples"


@cache
def load_examples(name: str) -> dict[str, Any]:
    """Lit openapi_examples/<name>.json (une seule fois grâce au cache)."""
    return json.loads((EXAMPLES_DIR / f"{name}.json").read_text(encoding="utf-8"))


def ok_response(name: str, description: str) -> dict[int | str, dict[str, Any]]:
    """Documentation de la réponse 200 d'une route, avec ses exemples réels."""
    return {
        200: {
            "description": description,
            "content": {"application/json": {"examples": load_examples(name)}},
        }
    }
