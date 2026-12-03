# Artefacts (modèles entraînés)

Dossier **non versionné** : il est produit par `make train`.

```text
artifacts/
├── models/
│   ├── <model_id>/
│   │   ├── model.joblib   Pipeline scikit-learn (standardisation + classifieur)
│   │   └── card.json      model card : hyperparamètres, métriques, seuil, données, versions
│   └── champion.json      modèle servi par défaut par l'API, et pourquoi
└── runs/
    └── run_<date>.json    classement des 6 modèles d'un entraînement
```

`model_id` = `<algorithme>-<date UTC>`, par exemple `gradient_boosting-20261129_151200`.

⚠️ Un fichier `.joblib` est un `pickle` Python : le charger **exécute du code**. Ne jamais
charger un modèle dont on ne connaît pas la provenance.
