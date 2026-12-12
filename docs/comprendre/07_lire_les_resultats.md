# 07 · Lire les résultats

[← Étape précédente](06_seuil_champion_metriques.md) · [Sommaire](README.md) · [Étape suivante →](08_explicabilite.md)

## En bref

- Les 6 modèles atteignent un ROC-AUC de test entre **0,978 et 0,990** sur 30 patients
  jamais vus.
- Le Gradient Boosting est le champion, mais **les écarts entre modèles sont petits** : ils
  sont du même ordre que la variation d'un pli de validation croisée à l'autre.
- Les scores de validation croisée, de validation et de test concordent : **pas de signe de
  surapprentissage ni de fuite**.

## Explication

### Le tableau complet (test : 30 patients, 3 355 cellules)

| Modèle | ROC-AUC CV | ROC-AUC val | ROC-AUC test | Précision | Sensibilité | Spécificité | F1 | FN | FP |
|---|---|---|---|---|---|---|---|---|---|
| **Gradient Boosting** ★ | 0,990 | **0,992** | **0,990** | 0,947 | 0,946 | 0,967 | 0,947 | 69 | 68 |
| Forêt aléatoire | 0,990 | 0,991 | 0,990 | 0,949 | 0,953 | 0,968 | 0,951 | 61 | 66 |
| Régression logistique | 0,987 | 0,991 | 0,985 | 0,945 | 0,930 | 0,966 | 0,937 | 90 | 70 |
| SVM (RBF) | 0,987 | 0,990 | 0,987 | 0,946 | 0,939 | 0,967 | 0,942 | 79 | 69 |
| KNN | 0,985 | 0,987 | 0,984 | 0,950 | 0,911 | 0,970 | 0,930 | 114 | 62 |
| Arbre de décision | 0,983 | 0,986 | 0,978 | 0,939 | 0,935 | 0,962 | 0,937 | 84 | 78 |

### Comment lire chaque colonne

Exemple : la ligne du Gradient Boosting. Pour la définition complète de chaque critère,
avec ses calculs et ses pièges, voir [Les critères d'évaluation, un par un](criteres.md).

**Les trois colonnes ROC-AUC** mesurent la même chose (la qualité du classement, voir
[fiche 06](06_seuil_champion_metriques.md#la-courbe-roc-et-le-roc-auc)), mais sur des
patients différents et à des moments différents du protocole :

| Colonne | Mesuré sur | Moment | Sert à | Valeur du champion |
|---|---|---|---|---|
| **ROC-AUC CV** | Les 140 patients du **train**, découpés en 5 plis : chaque pli est évalué par un modèle qui ne l'a pas vu ([fiche 05](05_entrainement.md#la-validation-croisée-groupée)) | Pendant le réglage des hyperparamètres | Choisir les hyperparamètres de chaque modèle | 0,990 : moyenne des 5 plis |
| **ROC-AUC val** | Les 30 patients de **validation**, jamais vus pendant l'entraînement | Après l'entraînement | Fixer le seuil et **choisir le champion** | 0,992 : le meilleur des 6, d'où le choix |
| **ROC-AUC test** | Les 30 patients de **test**, jamais utilisés pour aucune décision | À la toute fin | **Rapporter** la performance, rien d'autre | 0,990 : le chiffre à citer |

On lit ces trois colonnes ensemble : si elles sont proches, le modèle se comporte pareil
sur tous les groupes de patients (pas de surapprentissage ni de fuite). Si le test était
nettement plus bas que la CV, ce serait une alerte.

**Précision, sensibilité, spécificité et F1** dépendent du **seuil** (0,409 pour le
champion), alors que le ROC-AUC n'en dépend pas
([fiche 06](06_seuil_champion_metriques.md#les-métriques-et-leur-sens-médical)) :

| Colonne | Formule | Valeur du champion | Lecture |
|---|---|---|---|
| **Précision** | VP / (VP + FP) | 0,947 | 94,7 % des alertes sont de vraies cellules parasitées |
| **Sensibilité** | VP / (VP + FN) | 0,946 | 94,6 % des cellules parasitées du test sont détectées ; 69 sont manquées (colonne FN) |
| **Spécificité** | VN / (VN + FP) | 0,967 | 96,7 % des cellules saines sont reconnues saines ; 68 déclenchent une fausse alerte (colonne FP) |
| **F1** | 2·P·S / (P + S) | 0,947 | Précision et sensibilité sont toutes deux élevées et équilibrées |

**FN et FP** sont des nombres de cellules, sur 1 287 parasitées et 2 068 saines dans le test.
Avec VP et VN, ils forment la matrice de confusion de chaque modèle.

### Quatre lectures

**1. Les features explicites suffisent pour un très bon classement.**
Même la régression logistique, un modèle linéaire entièrement lisible, atteint 0,985.
Le travail de l'étape 03 porte l'essentiel de la performance ; l'algorithme ajoute peu.

**2. Les écarts entre modèles sont petits.**
Du meilleur au moins bon, le ROC-AUC de test va de 0,990 à 0,978 : 0,012 d'écart. En
validation croisée, le ROC-AUC d'un même modèle varie déjà d'environ ± 0,007 d'un pli de
patients à l'autre (fiche 05). Les écarts entre les meilleurs modèles sont donc du même
ordre que cette variation : avec 30 patients de test, il faut se garder de conclure qu'un
modèle est nettement supérieur aux autres.

Entre le Gradient Boosting et la forêt aléatoire, ex æquo, le choix sur la validation
retient le premier, qui est aussi **14 fois plus rapide** à entraîner (96 s contre 1 360 s).

**3. La sensibilité est ce qui distingue le plus les modèles.**
Elle va de 0,911 (KNN, 114 parasites manqués) à 0,953 (forêt, 61 manqués), alors que la
spécificité reste entre 0,962 et 0,970 pour tous. Pour une aide à la lecture, c'est la
sensibilité qui compte le plus : le KNN, malgré un ROC-AUC proche des autres, manque
presque deux fois plus de parasites que la forêt.

**4. Pas de surapprentissage ni de fuite.**
Pour le Gradient Boosting : CV 0,990, validation 0,992, test 0,990. Si le modèle avait
« appris par cœur » le train, ou si une fuite gonflait les scores, on verrait un test
nettement plus bas que la CV. Ce n'est pas le cas.

## Dans le code

- `artifacts/models/<model_id>/card.json` : toutes ces valeurs, modèle par modèle.
- [docs/experiments/2026-11-29_phase2_baseline_nih.md](../experiments/2026-11-29_phase2_baseline_nih.md) :
  le compte rendu de l'expérience.

## À faire soi-même

1. Dans Swagger : `GET /api/v1/models`. Retrouver le tableau ci-dessus dans le JSON
   (`val_roc_auc`, `test_metrics`).
2. Calculer la part de cellules parasitées manquées par le KNN : 114 / 1 287 ≈ 8,9 %.
3. `GET /api/v1/models/{model_id}` : comparer `cross_validation.best_score_mean`,
   `evaluation.val.metrics.roc_auc` et `evaluation.test.metrics.roc_auc` pour un modèle.

## Questions de contrôle

<details>
<summary>1. Peut-on dire que le Gradient Boosting est nettement meilleur que la régression logistique ?</summary>

Non. L'écart de ROC-AUC de test (0,990 contre 0,985) est du même ordre que la variation
observée entre plis de validation croisée (± 0,007). Avec 30 patients de test, cet écart peut
venir des patients tirés.
</details>

<details>
<summary>2. Quel critère départage le plus les modèles, ici ?</summary>

La sensibilité : de 0,911 (KNN) à 0,953 (forêt), soit de 114 à 61 parasites manqués. La
spécificité, elle, varie très peu.
</details>

<details>
<summary>3. Comment voit-on qu'il n'y a pas de surapprentissage ?</summary>

Les scores de validation croisée, de validation et de test sont très proches (0,990 / 0,992 /
0,990 pour le champion). Un surapprentissage ferait chuter le test.
</details>

<details>
<summary>4. Pourquoi avoir retenu le Gradient Boosting plutôt que la forêt, à score égal ?</summary>

La règle fixée d'avance est le meilleur ROC-AUC de validation, et il est devant de 0,0008.
En pratique, il est aussi 14 fois plus rapide à entraîner.
</details>
