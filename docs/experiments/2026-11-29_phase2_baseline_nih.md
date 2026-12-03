# Expérience 2026-11-29 — Baseline Phase 2 : 6 classifieurs sur features explicites (NIH)

| | |
|---|---|
| Run | `run_20261129_135559` |
| Features | version `2.0.0`, 78 features (8 familles) |
| Dataset | NIH/NLM Malaria, 27 558 cellules, 200 patients |
| Champion | `gradient_boosting-20261129_135559` |
| Reproduire | `make dataset && make train` (graine 42) |

## Question

Des features **explicites** (forme, couleur, texture, gradients, chromatine) suffisent-elles
à distinguer une cellule parasitée d'une cellule saine **chez des patients jamais vus** ?
Quel algorithme classique tire le mieux parti de ces features ?

## Protocole

1. **Dataset** : 27 558 cellules, toutes lisibles, sans doublon exact (SHA-256) ni
   conflit d'étiquette. `patient_id` lu dans le préfixe `C<n>` des noms de fichiers :
   200 patients (150 infectés, 50 sains), ce qui correspond à la cohorte publiée.
2. **Contrôle qualité** calculé sur la cellule seule (masque). Aucune image rejetée.
   Avertissements : 1 cellule parasitée et 17 saines sur 13 779 de chaque classe. Le QC
   n'est donc pas corrélé à l'étiquette, ce qu'on a vérifié parce que la première
   calibration l'était (voir *Incidents*).
3. **Split par patient**, stratifié infectés/sains, graine 42 : 140 / 30 / 30 patients
   (19 736 / 4 467 / 3 355 cellules). Aucune fuite (`leaked_groups = []`). La part de
   cellules parasitées varie selon la partition (51 % train, 54 % val, 38 % test),
   car les patients n'ont pas tous le même nombre de cellules.
4. **Hyperparamètres** : `GridSearchCV` avec `GroupKFold(5)` par patient sur le train,
   critère ROC-AUC. KNN et SVM sont cherchés sur un sous-échantillon de 8 000 cellules,
   puis le modèle final est ré-entraîné sur tout le train.
5. **Seuil** : indice de Youden sur la validation. **Champion** : meilleur ROC-AUC de
   validation. Le **test** ne sert qu'à rapporter les critères du cahier des charges :
   précision, sensibilité, spécificité, F1, ROC-AUC et matrice de confusion.

## Résultats (test : 30 patients jamais vus, 3 355 cellules)

| Modèle | ROC-AUC CV | ROC-AUC val | **ROC-AUC test** | Précision | Sensibilité | Spécificité | F1 | VP | FN | FP | VN | Durée |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| **Gradient Boosting** ★ | 0,9898 | **0,9923** | **0,990** | 0,947 | 0,946 | 0,967 | 0,947 | 1 218 | 69 | 68 | 2 000 | 96 s |
| Forêt aléatoire | 0,9896 | 0,9915 | 0,990 | 0,949 | 0,953 | 0,968 | 0,951 | 1 226 | 61 | 66 | 2 002 | 1 360 s |
| Régression logistique | 0,9873 | 0,9912 | 0,985 | 0,945 | 0,930 | 0,966 | 0,937 | 1 197 | 90 | 70 | 1 998 | 15 s |
| SVM (RBF) | 0,9869 | 0,9901 | 0,987 | 0,946 | 0,939 | 0,967 | 0,942 | 1 208 | 79 | 69 | 1 999 | 76 s |
| KNN | 0,9846 | 0,9875 | 0,984 | 0,950 | 0,911 | 0,970 | 0,930 | 1 173 | 114 | 62 | 2 006 | 8 s |
| Arbre de décision | 0,9834 | 0,9857 | 0,978 | 0,939 | 0,935 | 0,962 | 0,937 | 1 203 | 84 | 78 | 1 990 | 42 s |

★ champion, choisi sur la validation.

Hyperparamètres retenus :
- Gradient Boosting : `learning_rate=0.05, max_iter=200, max_leaf_nodes=31`
- Forêt aléatoire : `max_depth=None, max_features=0.3, min_samples_leaf=5`
- Régression logistique : `C=0.1`
- SVM : `C=3, gamma=0.003`
- KNN : `k=51, weights=distance`
- Arbre de décision : `max_depth=12, min_samples_leaf=50`

### Vérifications de bout en bout via l'API

- Les features calculées par l'API sur 10 images de test sont **identiques** à celles du
  dataset d'entraînement (écart maximal = 0 sur 78 features).
- Sur 200 cellules de test envoyées à `POST /predictions/cell` : sensibilité 0,93 et
  spécificité 0,94, cohérentes avec la model card compte tenu de la taille de
  l'échantillon. Temps médian de 32 ms par cellule.

## Ce qu'on en retient

1. **Les features explicites suffisent pour un ROC-AUC d'environ 0,98–0,99 sur NIH.**
   Même la régression logistique, totalement lisible, atteint 0,985.
2. **Les écarts entre modèles sont petits.** Le ROC-AUC de test va de 0,978 à 0,990, et les
   écarts entre les meilleurs modèles sont du même ordre que la variation entre plis de
   validation croisée (écart-type ≈ 0,007). Gradient Boosting et forêt aléatoire sont à
   égalité ; le Gradient Boosting est retenu sur la validation, et il est **14 fois plus
   rapide** à entraîner.
3. **La sensibilité est ce qui distingue le plus les modèles** : de 0,911 (KNN, 114
   parasites manqués) à 0,953 (forêt, 61 manqués), alors que la spécificité reste entre
   0,962 et 0,970.
4. **La chromatine porte le signal** (importance native).
   - Forêt aléatoire : les 6 features les plus importantes sont des `chrom_*`
     (`chrom_sat_shift` 0,25, `chrom_a_shift` 0,25, `chrom_area_ratio` 0,14…).
   - Arbre de décision : `chrom_a_shift` fait à lui seul 91 % du tri.
   - Régression logistique : `hist_gray_p05`, `chrom_a_shift`, `grad_mag_std`,
     `chrom_area_ratio`, `chrom_darkest_z` en tête.
   - Le Gradient Boosting (`HistGradientBoostingClassifier`) n'a pas d'importance native.
5. **Cohérence CV / val / test** (ex. Gradient Boosting : 0,990 / 0,992 / 0,990). Pas
   de signe de sur-apprentissage ni de fuite.

## Incidents et corrections

- **QC biaisé à la première calibration** : sur un échantillon de 800 cellules, un seuil
  de contraste RMS à 0,025 provoquait un avertissement pour 48 % des cellules saines contre
  2,5 % des parasitées (une cellule saine est uniforme).
  Les seuils ont été placés sous la plage normale du dataset. Résultat : 17 contre 1
  avertissements.
- **Fond noir NIH** : 25 à 35 % de pixels exactement noirs. En Phase 1, il expliquait la
  « sous-exposition de 28 % » et le contraste de Michelson toujours égal à 1. Toutes les
  mesures sont désormais faites sur le masque de la cellule.

## Limites

- **Un seul dataset** : un laboratoire, un type d'appareil, une coloration. Les chiffres
  valent pour ces conditions.
- **Unité = cellule déjà détourée** par les auteurs du dataset : pas d'étape de détection
  des candidats sur une photo de frottis entière.
- **Étiquettes au niveau de la cellule**, fournies par un seul lecteur expert : le
  « vrai » taux d'erreur des étiquettes est inconnu.
- **30 patients de test** : les écarts entre modèles sont trop petits pour affirmer qu'un
  algorithme est nettement meilleur qu'un autre.
- **Grilles en bordure** : KNN (`k=51`, valeur maximale de la grille) et SVM
  (`gamma=0.003`, valeur minimale). L'optimum est peut-être au-delà : élargir ces grilles.
- `SVC(probability=True)` est déprécié dans scikit-learn 1.9 (supprimé en 1.11). Il faut
  migrer vers `CalibratedClassifierCV(SVC(), ensemble=False)`.

## Améliorations possibles en Phase 2

1. Élargir les grilles de KNN et SVM ; migrer la calibration du SVM.
2. Étudier un seuil visant une sensibilité cible (par exemple 0,98 sur la validation) et
   mesurer son coût en fausses alertes.
