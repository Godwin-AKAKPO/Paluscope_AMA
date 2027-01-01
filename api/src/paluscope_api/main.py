"""Point d'entrée de l'API : création et configuration de l'application FastAPI.

Lancement :
    uv run uvicorn paluscope_api.main:app --reload
puis ouvrir http://localhost:8000/docs (Swagger UI).

`create_app()` est une "fabrique" : elle construit une application neuve à
chaque appel. Les tests s'en servent pour créer une application avec une
configuration de test (dossier de modèles temporaire, etc.).
"""

from __future__ import annotations

import logging
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import RedirectResponse

from . import __version__
from .core.config import Settings, get_settings
from .core.errors import register_error_handlers
from .routers import catalog, models, phase0, phase3, predictions, quality, system
from .services.model_registry import ModelRegistry

API_PREFIX = "/api/v1"  # le "v1" permettra de faire évoluer l'API sans casser les clients

DESCRIPTION = """
API de **PaluScope**, prototype de recherche pour l'assistance à la lecture de frottis
sanguins (paludisme, *Plasmodium falciparum*). Phase 2 du projet AMA · PIIA Cohorte 2.

## Ce que fait l'API

Pour l'image d'**une cellule** (globule rouge isolé) :

1. **isole la cellule** du fond (masque binaire) ;
2. **contrôle la qualité** technique (netteté, contraste, exposition) ;
3. **calcule ~80 caractéristiques explicites** : forme, couleur, texture, gradients et
   taches de chromatine (la signature du parasite sous coloration de Giemsa) ;
4. **estime la probabilité** que la cellule soit parasitée, avec un modèle de Machine
   Learning classique entraîné sur le dataset NIH ;
5. **décide** avec un seuil choisi sur des patients de validation.

## Par où commencer

1. `GET /api/v1/health` : l'API fonctionne-t-elle, quel modèle est servi ?
2. `GET /api/v1/models` : comparer les 6 algorithmes entraînés.
3. `POST /api/v1/predictions/cell` : bouton **Try it out**, choisir une image de cellule,
   **Execute**.

## Lire une décision

| `decision` | Signification |
|---|---|
| `PARASITE_SUSPECTE` | probabilité ≥ seuil du modèle : la cellule mérite l'attention du lecteur |
| `AUCUN_PARASITE_DETECTE` | probabilité < seuil |
| `NON_INTERPRETABLE` | image rejetée par le contrôle qualité : **aucune** prédiction n'est faite |

Le seuil n'est pas 0,5 : il est choisi par l'indice de Youden sur des patients de
validation, et il est indiqué dans chaque réponse (`prediction.threshold`).

## Erreurs

Toutes les erreurs ont la même forme, quel que soit le code HTTP :

```json
{"error": {"code": "UNSUPPORTED_IMAGE", "message": "texte lisible", "details": {}}}
```

Le champ `code` est **stable** : un client (le futur frontend React) doit s'appuyer sur
lui, pas sur `message`. Chaque route liste ses codes possibles, avec un exemple, dans sa
section *Responses*.

## Conventions

- Toutes les routes sont préfixées par `/api/v1`.
- Les modèles sont **entraînés hors ligne** (`make train`) ; l'API ne fait que les servir.
- Chaque route a un `operationId` égal au nom de sa fonction Python (`predict_cell`,
  `get_model`…) : un générateur de client TypeScript produira des noms lisibles.
- Les exemples de réponses de cette page sont de **vraies réponses** de l'API.

## Avertissement

PaluScope **ne délivre pas de diagnostic clinique**, ne prescrit aucun traitement et n'est
pas un dispositif médical validé. Une image rejetée pour qualité insuffisante n'est **pas**
un résultat négatif.
"""

# Description des groupes de routes, affichée dans Swagger.
TAGS_METADATA = [
    {"name": "Système", "description": "État du service."},
    {
        "name": "Qualité",
        "description": "Contrôle qualité technique d'une image, sans "
        "classification (livrable *Quality Analyzer*).",
    },
    {
        "name": "Prédictions",
        "description": "Analyse complète d'une ou plusieurs cellules : "
        "qualité, features, probabilité, décision.",
    },
    {
        "name": "Modèles",
        "description": "Résultats de l'entraînement : comparaison des "
        "6 classifieurs et model cards détaillées.",
    },
    {
        "name": "Données",
        "description": "Registre des datasets (provenance, licences, split "
        "par patient) et dictionnaire des features.",
    },
    {
        "name": "Phase 0",
        "description": "Démo de la Phase 0 (vision classique, sans modèle) : "
        "seuillages, HSV, zones candidates et fiche de lecture d'une image.",
    },
    {
        "name": "Phase 3",
        "description": "Découpage d'une photo entière de frottis mince en cellules, sans modèle.",
    },
]


def create_app(settings: Settings | None = None) -> FastAPI:
    """Construit l'application. `settings` permet aux tests d'injecter leur configuration."""
    settings = settings or get_settings()
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(name)s: %(message)s")

    @asynccontextmanager
    async def lifespan(app: FastAPI) -> AsyncIterator[None]:
        # Code exécuté UNE fois au démarrage (avant la première requête)…
        registry = ModelRegistry(
            artifacts_dir=settings.artifacts_path, preferred_default=settings.default_model_id
        )
        registry.refresh()
        app.state.registry = registry
        app.state.settings = settings
        yield
        # …et ici, une fois à l'arrêt (rien à libérer pour l'instant).

    app = FastAPI(
        title="PaluScope API",
        version=__version__,
        description=DESCRIPTION,
        openapi_tags=TAGS_METADATA,
        lifespan=lifespan,
        docs_url="/docs",  # Swagger UI
        redoc_url="/redoc",  # ReDoc
        openapi_url="/openapi.json",
        license_info={"name": "Usage de recherche et de formation"},
        contact={"name": "Équipe PaluScope — projet AMA · PIIA Cohorte 2"},
        # operationId = nom de la fonction (ex. "predict_cell") au lieu du nom
        # généré par défaut ("predict_cell_api_v1_predictions_cell_post").
        generate_unique_id_function=lambda route: route.name,
        # Réglages de l'interface Swagger UI :
        swagger_ui_parameters={
            "docExpansion": "list",  # routes listées, repliées
            "defaultModelsExpandDepth": 1,  # section "Schemas" visible mais repliée
            "defaultModelExpandDepth": 3,  # schémas imbriqués dépliés sur 3 niveaux
            "displayRequestDuration": True,  # affiche le temps de réponse après Execute
            "filter": True,  # barre de recherche par tag
            "tryItOutEnabled": True,  # formulaires directement éditables
        },
    )

    # CORS : autorise un frontend servi depuis une autre origine (ex. React sur le
    # port 5173) à appeler l'API depuis le navigateur. Vide par défaut = désactivé.
    if settings.cors_origins:
        app.add_middleware(
            CORSMiddleware,
            allow_origins=settings.cors_origins,
            allow_methods=["GET", "POST"],
            allow_headers=["*"],
        )

    register_error_handlers(app)
    for module in (system, quality, predictions, models, catalog, phase0, phase3):
        app.include_router(module.router, prefix=API_PREFIX)

    @app.get("/", include_in_schema=False)
    def root() -> RedirectResponse:
        """La racine redirige vers la documentation interactive."""
        return RedirectResponse(url="/docs")

    return app


# Instance utilisée par uvicorn : `uvicorn paluscope_api.main:app`
app = create_app()
