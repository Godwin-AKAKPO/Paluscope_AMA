# 05 · L'entraînement des 6 modèles

[← Étape précédente](04_decoupage_par_patient.md) · [Sommaire](README.md) · [Étape suivante →](06_seuil_champion_metriques.md)

## En bref

- On entraîne **6 algorithmes classiques** sur les 78 features.
- Pour chacun, on cherche les meilleurs **hyperparamètres** par **validation croisée par
  patient** sur le train.
- Le meilleur réglage est ensuite ré-entraîné sur **tout** le train.

## Explication

### Paramètres et hyperparamètres

- Les **paramètres** sont appris à partir des données : les poids d'une régression
  logistique, les seuils des nœuds d'un arbre.
- Les **hyperparamètres** sont choisis **avant** l'apprentissage : la profondeur maximale
  d'un arbre, le nombre de voisins du KNN. Il faut les régler sans tricher.

### Les 6 algorithmes

| Modèle | Idée | Hyperparamètres testés | Standardisation |
|---|---|---|---|
| Régression logistique | P(parasite) = σ(w·x + b) : un poids par feature | `C` (inverse de la régularisation) : 0,01 / 0,1 / 1 / 10 | Oui |
| KNN | Vote des k cellules du train les plus proches | `n_neighbors` : 5 / 15 / 31 / 51 ; `weights` : uniforme ou par distance | Oui |
| SVM (noyau RBF) | Frontière de marge maximale, non linéaire | `C` : 0,3 / 1 / 3 / 10 ; `gamma` : 0,003 / 0,01 / 0,03 | Oui |
| Arbre de décision | Suite de questions « feature ≤ seuil ? » | `max_depth` : 3 / 5 / 8 / 12 / illimitée ; `min_samples_leaf` : 1 / 10 / 50 | Non |
| Forêt aléatoire | Moyenne de 300 arbres entraînés sur des tirages différents | `max_depth`, `min_samples_leaf`, `max_features` | Non |
| Gradient Boosting | Arbres construits l'un après l'autre, chacun corrige les erreurs des précédents | `learning_rate`, `max_iter`, `max_leaf_nodes` | Non |

**Pourquoi standardiser certains modèles ?** La standardisation ramène chaque feature à une
moyenne de 0 et un écart-type de 1. Le KNN et le SVM calculent des distances : sans elle,
l'aire (≈ 12 000 px) écraserait une feature entre 0 et 1. La régression logistique pénalise
la taille des poids : il faut des features à la même échelle pour que la pénalité soit
juste. Les arbres comparent des seuils, feature par feature : l'échelle n'a aucun effet.

La standardisation est placée **dans un Pipeline** scikit-learn avec le classifieur. Ainsi
la moyenne et l'écart-type sont appris sur les seules données d'entraînement de chaque pli,
et le même calcul est réappliqué automatiquement dans l'API.

### La validation croisée groupée

Pour chaque combinaison d'hyperparamètres, `GridSearchCV` fait ceci :

```text
140 patients du train, répartis en 5 paquets (GroupKFold)

pli 1 : apprendre sur A B C D  →  mesurer le ROC-AUC sur E
pli 2 : apprendre sur A B C E  →  mesurer sur D
...
pli 5 : apprendre sur B C D E  →  mesurer sur A

score de la combinaison = moyenne des 5 ROC-AUC (± écart-type)
```

Les paquets sont faits **par patient** (même raison qu'à l'étape 04). La combinaison qui a
le meilleur score moyen est retenue. Le critère est le **ROC-AUC** : il mesure la qualité
du classement sans dépendre d'un seuil (étape 06).

### Trois précautions

1. **Ré-entraînement sur tout le train.** La validation croisée sert seulement à choisir le
   réglage. Le modèle final est ensuite appris sur les 19 736 cellules du train.
2. **Sous-échantillonnage pour KNN et SVM.** Leur coût augmente très vite avec le nombre
   d'exemples. La recherche d'hyperparamètres se fait sur 8 000 cellules tirées au hasard ;
   le modèle final, lui, utilise tout le train.
3. **Arrêt anticipé désactivé pour le Gradient Boosting.** Il tirerait au hasard des
   **cellules** (et non des patients) pour sa validation interne, ce qui réintroduirait une
   fuite.

## Dans le code

- [train.py](../../ml/src/paluscope_ml/train.py) : le protocole complet, étape par étape
  (lancé par `make train`).
- [models.py](../../ml/src/paluscope_ml/models.py) : construction des Pipelines.
- [ml/configs/models/](../../ml/configs/models/) : un fichier YAML commenté par algorithme,
  avec sa grille.
- [ml/configs/training.yaml](../../ml/configs/training.yaml) : nombre de plis, critère,
  graine.
- `artifacts/train.log` : le journal du dernier entraînement.

## Les chiffres réels

| Modèle | Combinaisons testées | Cellules pour la recherche | ROC-AUC CV (moyenne ± écart-type) | Réglage retenu | Durée |
|---|---|---|---|---|---|
| Gradient Boosting | 8 | 19 736 | 0,990 ± 0,007 | `learning_rate=0.05, max_iter=200, max_leaf_nodes=31` | 96 s |
| Forêt aléatoire | 8 | 19 736 | 0,990 ± 0,006 | `max_depth=None, max_features=0.3, min_samples_leaf=5` | 1 360 s |
| Régression logistique | 4 | 19 736 | 0,987 ± 0,006 | `C=0.1` | 15 s |
| SVM | 12 | 8 000 | 0,987 ± 0,008 | `C=3, gamma=0.003` | 76 s |
| KNN | 8 | 8 000 | 0,985 ± 0,007 | `k=51, weights=distance` | 8 s |
| Arbre de décision | 15 | 19 736 | 0,983 ± 0,007 | `max_depth=12, min_samples_leaf=50` | 42 s |

À remarquer :

- L'écart-type entre plis (≈ 0,007) est **plus grand** que les écarts entre la plupart des
  modèles. C'est un premier signe que leurs différences sont faibles.
- Pour le KNN (`k=51`, plus grande valeur testée) et le SVM (`gamma=0.003`, plus petite
  valeur testée), le meilleur réglage est **au bord de la grille**. L'optimum est peut-être
  au-delà : il faudrait élargir ces grilles.

## À faire soi-même

1. Ouvrir `artifacts/train.log` et suivre les étapes 1/4 à 4/4 d'un modèle.
2. Dans Swagger : `GET /api/v1/models/{model_id}` pour le Gradient Boosting. Lire
   `cross_validation.all_candidates` : les 8 combinaisons et leur score.
3. Ouvrir [gb.yaml](../../ml/configs/models/gb.yaml) et lire les commentaires.

## Questions de contrôle

<details>
<summary>1. Quelle différence entre un paramètre et un hyperparamètre ?</summary>

Le paramètre est appris à partir des données (un poids, un seuil de nœud). L'hyperparamètre
est fixé avant l'apprentissage (profondeur, nombre de voisins) et se règle par validation
croisée.
</details>

<details>
<summary>2. Pourquoi la validation croisée est-elle groupée par patient ?</summary>

Pour que chaque pli soit évalué sur des patients absents de son entraînement. Sinon le score
de chaque combinaison serait gonflé par la fuite, et on choisirait mal les hyperparamètres.
</details>

<details>
<summary>3. Pourquoi standardiser pour le KNN mais pas pour la forêt ?</summary>

Le KNN calcule des distances : une feature à grande échelle dominerait. Un arbre compare
chaque feature à un seuil, indépendamment des autres : l'échelle ne change rien.
</details>

<details>
<summary>4. Que signifie « meilleur réglage au bord de la grille » ?</summary>

La meilleure valeur est la plus grande (ou la plus petite) testée. Le vrai optimum est peut-être
au-delà : il faut élargir la grille pour le savoir.
</details>
