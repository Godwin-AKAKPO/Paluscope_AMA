# Guide de l'API

La documentation **de référence** est générée automatiquement à partir du code et toujours
à jour :

- **Swagger UI** : <http://localhost:8000/docs>. On peut y essayer chaque route avec
  *Try it out* → choisir un fichier → *Execute*.
- **ReDoc** : <http://localhost:8000/redoc>, plus confortable à lire.
- **Schéma OpenAPI brut** : <http://localhost:8000/openapi.json>. Il servira à générer le
  client TypeScript du futur frontend React.

Ce guide explique **comment** l'utiliser et **pourquoi** elle répond ce qu'elle répond.

## Démarrer

```bash
make install    # une fois
make dataset    # une fois (~5 min) : construit data/processed/nih_malaria/
make train      # une fois (~15 min) : entraîne les 6 modèles
make api        # lance le serveur sur http://localhost:8000
```

## Les routes

| Méthode | Route | Rôle |
|---|---|---|
| GET  | `/api/v1/health` | État du service et modèle servi par défaut |
| POST | `/api/v1/quality` | Contrôle qualité d'une image, sans classification |
| POST | `/api/v1/predictions/cell` | Analyse complète d'une cellule |
| POST | `/api/v1/predictions/batch` | Analyse complète d'un lot (max 50 par défaut) |
| GET  | `/api/v1/models` | Tableau comparatif des modèles entraînés |
| GET  | `/api/v1/models/{model_id}` | Model card complète (`champion` accepté) |
| POST | `/api/v1/models/reload` | Relire les modèles après un nouvel entraînement |
| GET  | `/api/v1/datasets` | Datasets du projet et leur statut |
| GET  | `/api/v1/datasets/{dataset_id}` | Registre, qualité par classe, split par patient |
| GET  | `/api/v1/features` | Dictionnaire des features |

## Exemples avec `curl`

```bash
# État du service
curl http://localhost:8000/api/v1/health

# Analyse d'une cellule (le fichier est envoyé en multipart/form-data, champ "file")
curl -X POST http://localhost:8000/api/v1/predictions/cell \
     -F "file=@data/raw/nih_malaria/Parasitized/C100P61ThinF_IMG_20150918_144104_cell_162.png"

# Même chose, avec un modèle précis et les valeurs des features
curl -X POST "http://localhost:8000/api/v1/predictions/cell?model_id=svm-20261129_150000&include_features=true" \
     -F "file=@cellule.png"

# Lot de plusieurs images : répéter le champ "files"
curl -X POST http://localhost:8000/api/v1/predictions/batch \
     -F "files=@cellule1.png" -F "files=@cellule2.png"
```

En Python :

```python
import httpx

with open("cellule.png", "rb") as f:
    r = httpx.post(
        "http://localhost:8000/api/v1/predictions/cell",
        files={"file": ("cellule.png", f, "image/png")},
    )
r.raise_for_status()
print(r.json()["prediction"])
```

## Lire une réponse de prédiction

```jsonc
{
  "filename": "C100P61ThinF_IMG_20150918_144104_cell_162.png",
  "sha256": "…",                       // empreinte du fichier reçu (traçabilité)
  "quality": {
    "status": "ACCEPTABLE",            // ACCEPTABLE | WARNING | REJECTED
    "reasons": [],
    "metrics": { "sharpness": 24.1, "brightness": 0.64, … }
  },
  "prediction": {
    "probability_parasitized": 0.98,   // null si qualité REJECTED
    "threshold": 0.47,                 // seuil du modèle, choisi sur la validation
    "decision": "PARASITE_SUSPECTE",   // PARASITE_SUSPECTE | AUCUN_PARASITE_DETECTE | NON_INTERPRETABLE
    "model": { "model_id": "…", "display_name": "…", "feature_version": "2.0.0" }
  },
  "chromatin": {                       // ce que le système a "vu" dans la cellule
    "n_blobs": 2, "area_ratio": 0.021, "blob_areas_px": [41, 12], …
  },
  "warnings": [],                      // à lire AVANT d'interpréter le résultat
  "features": null,                    // rempli si include_features=true
  "processing_ms": 48.2,
  "disclaimer": "…"
}
```

**Ordre de lecture recommandé :** d'abord `quality.status`, puis `warnings`, puis
`decision`, et enfin `probability_parasitized`.

## Erreurs

Toutes les erreurs ont la même forme :

```json
{ "error": { "code": "UNSUPPORTED_IMAGE", "message": "Fichier image illisible : …", "details": {"filename": "x.png"} } }
```

| HTTP | `code` | Cause |
|---|---|---|
| 400 | `EMPTY_FILE` | fichier vide |
| 404 | `MODEL_NOT_FOUND`, `DATASET_NOT_FOUND`, `DATASET_NOT_BUILT` | identifiant inconnu ou dataset non construit |
| 409 | `MODEL_INCOMPATIBLE` | modèle entraîné avec une autre version des features |
| 413 | `FILE_TOO_LARGE`, `BATCH_TOO_LARGE` | limites `PALUSCOPE_MAX_UPLOAD_MB` / `PALUSCOPE_MAX_BATCH_SIZE` |
| 415 | `UNSUPPORTED_IMAGE` | le contenu n'est pas une image décodable |
| 422 | `INVALID_REQUEST` | paramètre manquant ou mal formé (`details.problems` les liste) |
| 503 | `NO_MODEL_AVAILABLE` | aucun modèle entraîné : lancer `make train` |
| 500 | `INTERNAL_ERROR` | bug : le détail est dans les logs du serveur |

## Configuration

Toutes les variables sont facultatives (voir `.env.example`) :

| Variable | Défaut | Rôle |
|---|---|---|
| `PALUSCOPE_ARTIFACTS_DIR` | `artifacts` | dossier des modèles |
| `PALUSCOPE_PROCESSED_DIR` | `data/processed` | dossier des datasets construits |
| `PALUSCOPE_DEFAULT_MODEL_ID` | *(champion)* | forcer un modèle par défaut |
| `PALUSCOPE_MAX_UPLOAD_MB` | `10` | taille max d'une image |
| `PALUSCOPE_MAX_BATCH_SIZE` | `50` | nombre max d'images par lot |
| `PALUSCOPE_CORS_ORIGINS` | `[]` | origines web autorisées (frontend React) |
