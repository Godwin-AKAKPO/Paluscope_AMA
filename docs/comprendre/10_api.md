# 10 · L'API : comment tout est servi

[← Étape précédente](09_choix_et_limites.md) · [Sommaire](README.md)

L'API relève de la productisation, prévue en Phase 6 du cahier des charges. Elle est
gardée dans ce dépôt parce qu'elle sert les modèles de la Phase 2 sans rien changer au
protocole.

## En bref

- L'API **ne s'entraîne pas** : elle charge les modèles produits par `make train` et les
  sert.
- Pour chaque image, elle refait **exactement** la chaîne des étapes 02 et 03, puis applique
  le modèle et son seuil.
- Tout est documenté dans Swagger : http://localhost:8000/docs.

## Explication

### Le trajet d'une requête `POST /api/v1/predictions/cell`

```text
fichier envoyé
  │ 1. lecture sécurisée : taille ≤ 10 Mo, fichier non vide, décodage réel de l'image
  │ 2. choix du modèle : celui demandé (model_id) ou le champion par défaut
  │ 3. segmentation de la cellule                         (étape 02)
  │ 4. contrôle qualité                                   (étape 02)
  │ 5. 78 features, dont la chromatine                    (étape 03)
  │ 6. vecteur rangé dans l'ordre de l'entraînement       (feature_names de la model card)
  │ 7. probabilité : Pipeline = standardisation + classifieur
  ▼ 8. décision avec le seuil du modèle                   (étape 06)
réponse JSON
```

### Les règles de décision

| Situation | `decision` | Probabilité renvoyée ? |
|---|---|---|
| Qualité `REJECTED` | `NON_INTERPRETABLE` | Non : une image inexploitable n'est ni positive ni négative |
| Probabilité ≥ seuil | `PARASITE_SUSPECTE` | Oui |
| Probabilité < seuil | `AUCUN_PARASITE_DETECTE` | Oui |

La réponse contient aussi, quand c'est utile, des **avertissements** (`warnings`) :

- qualité `WARNING` : les raisons sont recopiées ;
- feature non calculable, remplacée par 0.

### Trois garanties de cohérence

1. **Même code.** L'API appelle `extract_features`, la fonction qui a construit le dataset.
2. **Même version.** Chaque modèle enregistre sa `feature_version`. Si elle diffère de celle
   du code, l'API refuse de le servir (erreur `MODEL_INCOMPATIBLE`, code 409).
3. **Même ordre.** Le vecteur est rangé selon la liste `feature_names` de la model card : une
   feature ne peut pas être prise pour une autre.

On l'a vérifié : sur 10 images de test, les features calculées par l'API sont
**identiques** à celles du dataset (écart maximal : 0).

### Les routes

| Route | Rôle |
|---|---|
| `GET /health` | L'API fonctionne-t-elle, un modèle est-il disponible ? |
| `POST /quality` | Contrôle qualité seul, sans classification |
| `POST /predictions/cell` | Analyse complète d'une cellule |
| `POST /predictions/batch` | Analyse de plusieurs images (50 au maximum) |
| `GET /models`, `GET /models/{id}` | Comparaison des modèles et model card détaillée |
| `POST /models/reload` | Relire les modèles après un nouvel entraînement |
| `GET /datasets`, `GET /datasets/{id}`, `GET /features` | Registre des données et dictionnaire des features |

Toutes les erreurs ont la même forme : `{"error": {"code", "message", "details"}}`. Le
champ `code` est stable : l'interface web (`web/`) s'appuie dessus pour
afficher un message clair.

## Dans le code

- [services/analysis.py](../../api/src/paluscope_api/services/analysis.py) : la chaîne
  complète et les règles de décision.
- [services/images.py](../../api/src/paluscope_api/services/images.py) : lecture sécurisée
  des fichiers.
- [services/model_registry.py](../../api/src/paluscope_api/services/model_registry.py) :
  modèles disponibles, champion, contrôle de compatibilité.
- [routers/](../../api/src/paluscope_api/routers/) : une route par fonction, avec sa
  documentation Swagger.
- [core/errors.py](../../api/src/paluscope_api/core/errors.py) : le catalogue des codes
  d'erreur.

## Les chiffres réels

- 200 cellules de test envoyées une par une à `POST /predictions/cell` : sensibilité 0,93,
  spécificité 0,94, cohérentes avec la model card vu la petite taille de l'échantillon.
- Temps médian : **32 ms** par cellule.
- 69 tests automatiques couvrent les routes, les cas d'erreur et la documentation Swagger.

## À faire soi-même

1. `make api`, puis ouvrir http://localhost:8000/docs.
2. `POST /predictions/cell` avec une cellule parasitée : suivre la réponse dans l'ordre
   `quality` → `prediction` → `chromatin` → `warnings`.
3. Envoyer une image unie (par exemple un carré gris) : le contrôle qualité la rejette
   (contraste nul) et la décision est `NON_INTERPRETABLE`, sans probabilité.
4. Envoyer un fichier texte : observer l'erreur `UNSUPPORTED_IMAGE` (code 415).

## Questions de contrôle

<details>
<summary>1. Pourquoi l'API ne renvoie-t-elle pas de probabilité pour une image rejetée ?</summary>

Parce qu'une image inexploitable ne permet aucune conclusion. Renvoyer une probabilité
laisserait croire à un résultat négatif ou positif.
</details>

<details>
<summary>2. Comment garantit-on que l'API calcule les mêmes features qu'à l'entraînement ?</summary>

Même fonction (`extract_features`), même version vérifiée (`FEATURE_VERSION`), même ordre
des colonnes (`feature_names` de la model card). Vérifié : écart de 0 sur des images de test.
</details>

<details>
<summary>3. Que faire après un nouvel entraînement pour que l'API serve les nouveaux modèles ?</summary>

Appeler `POST /api/v1/models/reload`, ou redémarrer l'API.
</details>
