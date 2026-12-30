# PaluScope : aide à la lecture de frottis sanguins (paludisme)

Projet AMA · PIIA Cohorte 2 (Machine Learning). Chaîne de vision et d'apprentissage
**explicable** pour l'assistance à la lecture de frottis sanguins (paludisme,
*P. falciparum*), exposée sous forme d'**API REST documentée avec Swagger** et d'une
**interface web** qui présente les Phases 0 à 3.

> **Avertissement médical.** PaluScope est un prototype de recherche, de formation et
> d'assistance à la lecture. Il ne délivre **aucun diagnostic clinique**, ne prescrit aucun
> traitement et n'est pas un dispositif médical validé.

```text
Image d'une cellule → contrôle qualité → features explicites → classifieur → parasite suspecté ?
```

Le projet a deux parties, qui tournent en même temps :

| Partie | Rôle | Adresse |
|---|---|---|
| **API** (Python, FastAPI) | Calculs : contrôle qualité, features, prédictions, résultats des modèles | <http://localhost:8000/docs> |
| **Interface web** (React) | Page d'accueil et tableau de bord des Phases 0 à 3 | <http://localhost:5173> |

## Démarrer le projet

### Prérequis

| Outil | Version | Vérifier avec |
|---|---|---|
| Python | 3.12 (fixé par `.python-version` ; uv le télécharge s'il manque) | `uv python find` |
| [uv](https://docs.astral.sh/uv/) (gestionnaire Python) | récent | `uv --version` |
| Node.js | 20 ou plus | `node -v` |
| make | — | `make --version` |

Installer uv s'il manque : `curl -LsSf https://astral.sh/uv/install.sh | sh`

### Cas 1 : la machine est déjà prête (lancement quotidien)

Si les modèles sont déjà entraînés (dossier `artifacts/models/`) et les dépendances
installées, il suffit d'ouvrir **deux terminaux** à la racine du dépôt :

```bash
# Terminal 1 : l'API
make api
```

```bash
# Terminal 2 : l'interface web
make web
```

Puis ouvrir <http://localhost:5173> dans le navigateur. Pour tout arrêter : `Ctrl+C` dans
chaque terminal.

### Cas 2 : première installation (après un `git clone`)

Les images et les modèles ne sont **pas versionnés** (trop volumineux). Ils sont
téléchargés et reconstruits une fois, dans cet ordre :

```bash
# 1. Récupérer le code
git clone https://github.com/Godwin-AKAKPO/Paluscope_AMA.git
cd Paluscope_AMA

# 2. Installer les dépendances Python (crée le dossier .venv)
make install

# 3. Installer les dépendances de l'interface web (~90 Mo dans web/node_modules)
make web-install
```

```bash
# 4. Télécharger les images et construire le dataset de features (~5 min de calcul)
make dataset

# 5. Entraîner et comparer les 6 modèles (~15 min)
make train
```

`make dataset` télécharge d'abord les 27 558 images NIH (environ 350 Mo) si elles ne sont
pas déjà dans `data/raw/nih_malaria/`, et les range au bon endroit :

- d'abord **Kaggle** (dataset `iarunava/cell-images-for-detecting-malaria`, bibliothèque
  `kagglehub`). Kaggle demande des identifiants : un fichier `~/.kaggle/kaggle.json`, ou les
  variables `KAGGLE_USERNAME` et `KAGGLE_KEY` ;
- sans identifiants, ou si Kaggle échoue, le script passe **automatiquement** à l'archive
  officielle de la **NLM** (lien public, aucun compte, 353 Mo).

Si les images sont déjà présentes, rien n'est retéléchargé. Le téléchargement seul se lance
avec `make data-download`. Sans connexion, on peut aussi les placer à la main : voir
[data/README.md](data/README.md).

Ensuite, lancer le projet comme dans le **cas 1** (`make api` puis `make web`).

> Pour un essai rapide, `make dataset-quick` utilise seulement 300 images par classe. Les
> résultats ne sont alors pas ceux du rapport.

### Voir ou refaire la Phase 3 (test sur des photos d'Ouganda)

**Pour la voir, il n'y a rien à calculer.** Ses résultats sont versionnés dans
`web/public/phases/phase3/` : ouvrir <http://localhost:5173/projet#phase3>. L'onglet « Essayer le
découpage » demande seulement que l'API tourne (`make api`), même sans modèle entraîné.

**Pour la refaire de zéro**, après `make dataset` et `make train` :

```bash
# 1. Explorer NIH : PCA, groupes, images atypiques (~2 min)
make phase3-explore
```

2. Télécharger à la main les photos ougandaises et les décompresser dans
   `data/raw/uganda_thin/` : voir [data/README.md](data/README.md). Ce téléchargement n'est pas
   automatisé.

```bash
# 3. Découper les 1 003 photos et mesurer les cellules (~1 h 20 sur 4 cœurs)
make phase3-external

# 4. Tester le modèle champion, sans le réentraîner (~1 min)
make phase3-transfer

# 5. Copier les résultats vers les pages du site
make phase3-web
```

> L'étape 3 n'enregistre ses résultats qu'à la fin : laisser l'ordinateur branché et empêcher sa mise
> en veille. Un modèle réentraîné peut donner des chiffres légèrement différents.

### Vérifier que tout fonctionne

1. <http://localhost:8000/docs> affiche la documentation Swagger de l'API.
2. <http://localhost:5173> affiche la page d'accueil ; le bouton vers le tableau de bord
   mène à <http://localhost:5173/projet>.
3. En haut du tableau de bord, le badge indique **« API connectée · 6 modèles »**.

### Les adresses utiles

| Adresse | Contenu |
|---|---|
| <http://localhost:5173/> | Page d'accueil (présentation du projet) |
| <http://localhost:5173/projet> | Tableau de bord : Phase 0, Phase 1, Phase 2 (Données, Résultats des modèles, Analyser une cellule), Phase 3 |
| <http://localhost:8000/docs> | Documentation interactive de l'API (Swagger) |

### En cas de problème

| Symptôme | Cause probable | Solution |
|---|---|---|
| Badge « API injoignable » dans le tableau de bord | L'API n'est pas lancée | `make api` dans un autre terminal |
| Le badge indique « 0 modèles », ou l'API renvoie `NO_MODEL_AVAILABLE` | Modèles non entraînés | `make dataset` puis `make train` |
| `address already in use` au lancement | Le port 8000 ou 5173 est déjà pris (projet déjà lancé ?) | Fermer l'autre terminal, ou `lsof -i :8000` pour trouver le processus |
| `make web` : erreur `vite: not found` | Dépendances web non installées | `make web-install` |
| La page Données est vide | Dataset non construit | `make dataset` |
| La Phase 3 affiche « Résultats de la Phase 3 introuvables » | Dossier `web/public/phases/phase3/` absent | `git pull`, ou refaire la Phase 3 puis `make phase3-web` |
| `make phase3-external` : « Introuvable » | Photos ougandaises absentes | Voir `data/README.md` |
| `make dataset` : « Téléchargement impossible » | Pas de connexion, ou Kaggle et la NLM injoignables | Réessayer, ou placer les images à la main (voir `data/README.md`) |

### Les autres commandes

```bash
make help            # liste toutes les commandes
make test            # lance tous les tests (core, ml, api)
make lint            # vérifie le style du code
```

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
│   │   ├── fields.py                 photo entière → cellules isolées (Phase 3)
│   │   ├── stain.py                  mesure et transfert de la teinte (Phase 3)
│   │   └── synthetic.py              cellules artificielles pour les tests (aucune valeur biologique)
│   └── tests/                        29 tests : lecture, segmentation, qualité, features, split
│
├── ml/                               ── APPRENTISSAGE (hors ligne)
│   ├── pyproject.toml                dépendances : core, scikit-learn, joblib, pyarrow, pyyaml
│   ├── configs/
│   │   ├── dataset.yaml              dossiers d'images, étiquettes, ratios du split, graine
│   │   ├── phase3.yaml               réglages et sources de données de la Phase 3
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
│   │   ├── phase3/                   exploration NIH, découpage ougandais, test hors NIH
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
│   │   │   ├── catalog.py            GET  /datasets, /datasets/{id}, /features
│   │   │   ├── phase0.py             POST /phase0/analyze (démo de vision classique de la Phase 0)
│   │   │   └── phase3.py             POST /phase3/segment (découpage d'une photo de frottis)
│   │   ├── phase0/                   code Python d'origine de la Phase 0, recopié sans modification
│   │   ├── schemas/                  format EXACT de chaque réponse (Pydantic → Swagger)
│   │   └── services/
│   │       ├── images.py             lecture sécurisée des fichiers (taille, décodage réel)
│   │       ├── model_registry.py     modèles disponibles, champion, chargement paresseux
│   │       └── analysis.py           la chaîne complète pour une cellule + règles de décision
│   └── tests/                        toutes les routes, cas normaux et cas d'erreur
│
├── web/                              ── INTERFACE WEB (React + Vite) — voir web/README.md
│   ├── src/components/landing/       page d'accueil (/)
│   ├── src/phases/                   tableau de bord : navigation par phase, Phases 0, 1 et 3
│   ├── src/pages/                    Phase 2 : Données, Résultats des modèles, Analyser une cellule
│   ├── src/data/content.ts           tous les textes de la page d'accueil
│   ├── public/phases/                données et images statiques des Phases 0, 1 et 3
│   ├── scripts/export_phases.py      régénère les Phases 0 et 1 depuis le dépôt PaluScope
│   └── scripts/export_phase3.py      régénère la Phase 3 (make phase3-web)
│
├── data/            (non versionné)  images brutes et dataset construit — voir data/README.md
├── artifacts/       (non versionné)  modèles entraînés — voir artifacts/README.md
└── docs/
    ├── architecture.md               schéma d'ensemble, choix techniques justifiés, limites
    ├── api.md                        guide d'utilisation de l'API (curl, Python, erreurs)
    ├── comprendre/                   une fiche par étape : phase2/ et phase3/
    ├── experiments/                  un compte rendu par expérience (alimente le rapport)
    └── rapport/                      rapport PDF des Phases 0 à 3 (et sa version précédente, Phases 0 à 2)
```

Comment les morceaux s'articulent, et pourquoi : [docs/architecture.md](docs/architecture.md).

## Protocole scientifique (résumé)

| Étape | Règle |
|---|---|
| Données | NIH : 27 558 cellules, 200 patients (150 infectés, 50 sains) |
| Split | **Par patient** (70/15/15), stratifié infectés/sains, contrôle anti-fuite |
| Hyperparamètres | `GroupKFold` à 5 plis **par patient** sur le train, critère ROC-AUC |
| Choix du champion | Meilleur ROC-AUC sur la **validation** (30 patients, 4 467 cellules) |
| Seuil de décision | Indice de Youden, calculé sur la **validation** pour le modèle retenu |
| Résultats rapportés | Sur le **test**, en dernier (30 patients jamais vus, 3 355 cellules) : précision, sensibilité, spécificité, F1, ROC-AUC, matrice de confusion |

Ordre d'utilisation des données : **entraînement → validation → test**. Le test
n'intervient dans aucune décision.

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

**Hors de ce laboratoire (Phase 3)**, le champion passe de 94,6 % à **83,9 %** de parasites détectés, sur 3 714
cellules parasitées de photos ougandaises. En comptant les cellules perdues au découpage, la chaîne complète en
détecte 62 %. Détails : [docs/experiments/2026-12-30_phase3_transfert_ouganda.md](docs/experiments/2026-12-30_phase3_transfert_ouganda.md).

Pour comprendre chaque étape et chaque critère : [docs/comprendre/](docs/comprendre/README.md).
Analyse complète : [docs/experiments/2026-11-29_phase2_baseline_nih.md](docs/experiments/2026-11-29_phase2_baseline_nih.md).

## Équipe et conventions Git

| Branche | Usage |
|---|---|
| `main` | version stable, intégrée via Pull Request |
| `godwin/*`, `benoit/*` | travail de chacun |

Avant chaque PR : `make lint` et `make test` doivent passer.
