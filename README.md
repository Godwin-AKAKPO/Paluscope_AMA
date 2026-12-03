# PaluScope API — Phase 2 : apprentissage supervisé

Projet AMA · PIIA Cohorte 2 (Machine Learning). Chaîne de vision et d'apprentissage
**explicable** pour l'assistance à la lecture de frottis sanguins (paludisme,
*P. falciparum*), exposée sous forme d'**API REST documentée avec Swagger**.

> **Avertissement médical.** PaluScope est un prototype de recherche, de formation et
> d'assistance à la lecture. Il ne délivre **aucun diagnostic clinique**, ne prescrit aucun
> traitement et n'est pas un dispositif médical validé.

```text
Image d'une cellule → contrôle qualité → features explicites → classifieur → parasite suspecté ?
```

## Démarrage rapide

Prérequis : Python 3.11+ et [uv](https://docs.astral.sh/uv/).

```bash
make install         # crée .venv et installe tout
make dataset         # 27 558 images NIH → data/processed/nih_malaria/ (~5 min, 4 cœurs)
make train           # entraîne et compare les 6 modèles (~15 min)
make api             # http://localhost:8000/docs
make test            # tous les tests

# Interface web (Node.js 20+), dans un second terminal, l'API étant lancée :
make web-install     # une seule fois
make web             # http://localhost:5173
```

Les images doivent d'abord être placées dans `data/raw/nih_malaria/` (voir
[data/README.md](data/README.md)).

## Structure du dépôt — rôle de chaque fichier

```text
PaluScope-API/
├── pyproject.toml          workspace uv : relie les 3 sous-projets, outils de dev (pytest, ruff)
├── uv.lock                 versions exactes de TOUTES les dépendances (généré par uv)
├── Makefile                commandes du projet (make help)
├── .env.example            variables de configuration de l'API (à copier en .env)
├── .gitignore              exclut .venv, data/, artifacts/
│
├── packages/paluscope_core/          ── BIBLIOTHÈQUE SCIENTIFIQUE (image → nombres)
│   ├── pyproject.toml                dépendances : numpy, opencv, scikit-image, scipy, pandas
│   ├── src/paluscope_core/
│   │   ├── io.py                     lire n'importe quelle image → RGB uint8 ; SHA-256
│   │   ├── color.py                  conversions gris / HSV / L*a*b* (plages documentées)
│   │   ├── segmentation.py           masque de la cellule ; taches de chromatine (seuil robuste)
│   │   ├── quality.py                netteté, contraste, exposition → ACCEPTABLE/WARNING/REJECTED
│   │   ├── features/
│   │   │   ├── geometric.py          forme : aire, circularité 4πA/P², excentricité…   (geom_)
│   │   │   ├── colorimetric.py       couleur RGB/HSV/Lab, histogramme du gris          (color_, hist_)
│   │   │   ├── texture.py            textures GLCM (Haralick) et LBP                    (glcm_, lbp_)
│   │   │   ├── gradients.py          gradients de Sobel et HOG                          (grad_, hog_)
│   │   │   ├── chromatin.py          taches sombres = signature du parasite             (chrom_)
│   │   │   └── extractor.py          assemble tout ; FEATURE_VERSION ; liste des features
│   │   ├── registry.py               catalogue des datasets ; patient_id lu dans le nom NIH
│   │   ├── splitting.py              découpage train/val/test PAR PATIENT, stratifié, anti-fuite
│   │   └── synthetic.py              cellules artificielles pour les tests (aucune valeur biologique)
│   └── tests/                        29 tests : lecture, segmentation, qualité, features, split
│
├── ml/                               ── APPRENTISSAGE (hors ligne)
│   ├── pyproject.toml                dépendances : core, scikit-learn, joblib, pyarrow, pyyaml
│   ├── configs/
│   │   ├── dataset.yaml              dossiers d'images, étiquettes, ratios du split, graine
│   │   ├── training.yaml             validation croisée, seuil, critère du champion
│   │   └── models/*.yaml             un fichier par algorithme : grille d'hyperparamètres commentée
│   ├── src/paluscope_ml/
│   │   ├── build_dataset.py          images → features.parquet + manifest.json (parallèle)
│   │   ├── data.py                   relit le parquet → X, y, groupes par partition
│   │   ├── models.py                 les 6 classifieurs dans des Pipelines scikit-learn
│   │   ├── evaluate.py               précision, sensibilité, spécificité, F1, ROC-AUC, matrice de confusion
│   │   ├── explain.py                importance native des features
│   │   ├── model_store.py            sauvegarde/relecture des modèles et model cards
│   │   ├── train.py                  orchestre : recherche CV → seuil → évaluation → champion
│   │   ├── common.py                 utilitaires (YAML, JSON, versions, chemins)
│   │   └── testing.py                construit dataset + modèles synthétiques pour les tests
│   └── tests/                        métriques vérifiées à la main ; chaîne complète
│
├── api/                              ── API REST (en ligne)
│   ├── pyproject.toml                dépendances : core, ml, fastapi, uvicorn, pydantic-settings
│   ├── src/paluscope_api/
│   │   ├── main.py                   crée l'application, texte d'accueil Swagger, routes, CORS
│   │   ├── dependencies.py           objets injectés dans les routes (registre, configuration)
│   │   ├── core/config.py            configuration par variables PALUSCOPE_*
│   │   ├── core/errors.py            format d'erreur unique {"error": {code, message, details}}
│   │   ├── routers/                  une route = une URL + sa documentation Swagger
│   │   │   ├── system.py             GET  /health
│   │   │   ├── quality.py            POST /quality
│   │   │   ├── predictions.py        POST /predictions/cell, /predictions/batch
│   │   │   ├── models.py             GET  /models, /models/{id} ; POST /models/reload
│   │   │   └── catalog.py            GET  /datasets, /datasets/{id}, /features
│   │   ├── schemas/                  format EXACT de chaque réponse (Pydantic → Swagger)
│   │   └── services/
│   │       ├── images.py             lecture sécurisée des fichiers (taille, décodage réel)
│   │       ├── model_registry.py     modèles disponibles, champion, chargement paresseux
│   │       └── analysis.py           la chaîne complète pour une cellule + règles de décision
│   └── tests/                        toutes les routes, cas normaux et cas d'erreur
│
├── web/                              ── INTERFACE WEB (React) — voir web/README.md
│   └── src/                          pages Résultats, Données, Analyser ; graphiques SVG
│
├── data/            (non versionné)  images brutes et dataset construit — voir data/README.md
├── artifacts/       (non versionné)  modèles entraînés — voir artifacts/README.md
└── docs/
    ├── architecture.md               schéma d'ensemble, choix techniques justifiés, limites
    ├── api.md                        guide d'utilisation de l'API (curl, Python, erreurs)
    ├── comprendre/                   une fiche par étape pour comprendre la Phase 2
    └── experiments/                  un compte rendu par expérience (alimente le rapport)
```

Comment les morceaux s'articulent, et pourquoi : [docs/architecture.md](docs/architecture.md).

## Protocole scientifique (résumé)

| Étape | Règle |
|---|---|
| Données | NIH : 27 558 cellules, 200 patients (150 infectés, 50 sains) |
| Split | **Par patient** (70/15/15), stratifié infectés/sains, contrôle anti-fuite |
| Hyperparamètres | `GroupKFold` à 5 plis **par patient** sur le train, critère ROC-AUC |
| Seuil de décision | Indice de Youden, calculé sur la **validation** |
| Choix du champion | Meilleur ROC-AUC sur la **validation** |
| Résultats rapportés | Sur le **test** (patients jamais vus) : précision, sensibilité, spécificité, F1, ROC-AUC, matrice de confusion |

### Résultats actuels (test : 30 patients jamais vus)

| Modèle | ROC-AUC test | Précision | Sensibilité | Spécificité | F1 |
|---|---|---|---|---|---|
| **Gradient Boosting** (champion) | 0,990 | 0,947 | 0,946 | 0,967 | 0,947 |
| Forêt aléatoire | 0,990 | 0,949 | 0,953 | 0,968 | 0,951 |
| SVM (RBF) | 0,987 | 0,946 | 0,939 | 0,967 | 0,942 |
| Régression logistique | 0,985 | 0,945 | 0,930 | 0,966 | 0,937 |
| KNN | 0,984 | 0,950 | 0,911 | 0,970 | 0,930 |
| Arbre de décision | 0,978 | 0,939 | 0,935 | 0,962 | 0,937 |

Ces performances portent sur le seul dataset NIH (un laboratoire, un type d'appareil).
Pour comprendre chaque étape et chaque critère : [docs/comprendre/](docs/comprendre/README.md).
Analyse complète : [docs/experiments/2026-11-29_phase2_baseline_nih.md](docs/experiments/2026-11-29_phase2_baseline_nih.md).

## Équipe et conventions Git

| Branche | Usage |
|---|---|
| `main` | version stable, intégrée via Pull Request |
| `godwin/*`, `benoit/*` | travail de chacun |

Avant chaque PR : `make lint` et `make test` doivent passer.
