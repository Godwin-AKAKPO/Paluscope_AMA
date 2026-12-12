# Architecture

## Vue d'ensemble

```text
                 ┌──────────────────────────── HORS LIGNE (commandes make) ──────────────────────┐
                 │                                                                               │
 data/raw/  ───► │  ml: build_dataset ──► data/processed/  ──► ml: train ──► artifacts/models/   │
 (images)        │        │                (features +               │        (model.joblib +    │
                 │        │                 manifest)                │         card.json)        │
                 └────────┼──────────────────────────────────────────┼───────────────────────────┘
                          │ importe                                   │ importe
                          ▼                                           ▼
                 ┌─────────────────────────── paluscope_core ───────────────────────────┐
                 │ io · color · segmentation · quality · features · registry · splitting │
                 └───────────────────────────────────▲──────────────────────────────────┘
                                                     │ importe (même code !)
                 ┌───────────────────────────── EN LIGNE ───────────┼─────────────────────┐
 client HTTP ──► │  api: routers ──► services ──► paluscope_core + modèle chargé          │
 (Swagger,       │                     ▲                                                  │
  React, curl)   │                     └── lit artifacts/models/ et data/processed/       │
                 └────────────────────────────────────────────────────────────────────────┘
```

**Principe central** : le calcul des features existe en **un seul exemplaire**, dans
`paluscope_core`. L'entraînement et l'API l'appellent tous les deux. Un modèle reçoit donc
toujours, en production, des nombres calculés exactement comme à l'entraînement. La
`FEATURE_VERSION` enregistrée dans chaque model card le garantit : l'API refuse (erreur 409)
un modèle entraîné avec une autre version.

## Les trois sous-projets

| Dossier | Package Python | Rôle | Dépend de |
|---|---|---|---|
| `packages/paluscope_core` | `paluscope_core` | Calcul scientifique : image → nombres | numpy, opencv, scikit-image |
| `ml/` | `paluscope_ml` | Dataset, entraînement, évaluation (hors ligne) | core, scikit-learn |
| `api/` | `paluscope_api` | API REST, inférence (en ligne) | core, ml, FastAPI |

Les trois forment un **workspace uv** (fichier `pyproject.toml` racine) : un seul `.venv`,
un seul `uv.lock`, installés en mode éditable par `uv sync`.

## Couches de l'API

| Couche | Dossier | Responsabilité | Ne fait PAS |
|---|---|---|---|
| Routes | `api/.../routers/` | URL, paramètres, documentation Swagger | de calcul |
| Schémas | `api/.../schemas/` | Format exact des réponses (Pydantic) | de logique |
| Services | `api/.../services/` | Lecture des fichiers, registre des modèles, analyse | de HTTP |
| Config / erreurs | `api/.../core/` | Variables d'environnement, format d'erreur unique | — |

## Choix et justifications

| Choix | Pourquoi |
|---|---|
| Features calculées **sur la cellule seule** (masque) | Le fond noir NIH (25–35 % de l'image) faussait les mesures de la Phase 1 (sous-exposition de 28 %, contraste de Michelson toujours égal à 1). |
| Famille `chrom_` (taches de chromatine) | Signature directe du parasite, mesurée avec un seuil robuste propre à chaque cellule (médiane − 3·1.4826·MAD). Chaque feature atteint à elle seule un ROC-AUC d'environ 0,96 sur un échantillon. |
| Split **par patient**, stratifié | Évite la fuite intra-patient. La stratification garantit que chaque partition contient des patients sains. |
| `GroupKFold` dans la recherche d'hyperparamètres | La validation croisée doit elle aussi ne jamais couper un patient. |
| Seuil choisi sur la **validation** (Youden) | Le test reste vierge de toute décision. |
| Champion choisi sur la **validation** | Idem : le test sert seulement à rapporter. |
| `Pipeline` scikit-learn | La standardisation est ré-apprise dans chaque pli (pas de fuite), et sauvegardée avec le modèle. |
| Routes `def` (et non `async def`) | Le calcul est intensif pour le processeur : FastAPI exécute ces routes dans un pool de threads, sans bloquer le serveur. |
| Qualité `REJECTED` ⇒ `NON_INTERPRETABLE` | Une image inexploitable n'est ni positive ni négative (règle déontologique). |

## Limites connues

- **Unité = cellule isolée.** L'API classe une cellule déjà détourée par les auteurs du
  dataset NIH. Il n'y a pas d'étape de détection des candidats sur une photo de frottis
  entière.
- **Un seul dataset.** Tous les modèles ont appris et ont été évalués sur NIH (un
  laboratoire, un appareil, une coloration) : les chiffres valent pour ces conditions.
- **Pas d'authentification.** À ajouter avant toute exposition hors du poste local.
