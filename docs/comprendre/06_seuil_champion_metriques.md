# 06 · Seuil, champion et métriques

[← Étape précédente](05_entrainement.md) · [Sommaire](README.md) · [Étape suivante →](07_lire_les_resultats.md)

## En bref

- Un modèle donne une **probabilité**. Pour décider, il faut un **seuil** : on le choisit
  sur la validation avec l'**indice de Youden**.
- Le **champion** est le modèle qui a le meilleur ROC-AUC **sur la validation**.
- Sur le test, on rapporte les critères demandés par le cahier des charges : précision,
  sensibilité, spécificité, F1, ROC-AUC et matrice de confusion.

## Explication

### La matrice de confusion

Une fois le seuil fixé, chaque cellule tombe dans une des quatre cases :

|  | Prédite parasitée | Prédite saine |
|---|---|---|
| **Vraiment parasitée** | VP (vrai positif) | **FN** (parasite manqué) |
| **Vraiment saine** | **FP** (fausse alerte) | VN (vrai négatif) |

Toutes les métriques se calculent à partir de ces quatre nombres. Chacune est expliquée
en détail, avec nos chiffres, dans [Les critères d'évaluation, un par un](criteres.md).

### Les métriques et leur sens médical

Ce sont les critères de la section 8 du cahier des charges (page 3) :

| Métrique | Formule | Question à laquelle elle répond |
|---|---|---|
| **Sensibilité** (rappel) | VP / (VP + FN) | Parmi les cellules parasitées, combien en détecte-t-on ? |
| **Spécificité** | VN / (VN + FP) | Parmi les cellules saines, combien reconnaît-on comme saines ? |
| Précision (VPP) | VP / (VP + FP) | Parmi les alertes, combien sont justes ? |
| F1 | 2·P·S / (P + S) | Compromis entre précision et sensibilité |
| **ROC-AUC** | aire sous la courbe ROC | Probabilité qu'une cellule parasitée tirée au hasard ait un score plus élevé qu'une saine |

Le code calcule aussi l'**exactitude** (part de cellules bien classées), qui n'est pas dans
la liste du cahier des charges.

Manquer un parasite (FN) et donner une fausse alerte (FP) n'ont pas le même coût : un FN
peut faire passer un malade pour sain, un FP coûte une vérification au microscopiste. Pour
un outil d'aide à la lecture, la **sensibilité** est la plus importante.

Attention : la **précision** et le **F1** dépendent de la proportion de cellules parasitées.
Elle vaut 53,6 % en validation et 38,4 % en test (étape 04) : ces deux métriques ne se
comparent donc pas directement d'une partition à l'autre. La sensibilité, la spécificité et
le ROC-AUC, elles, n'en dépendent pas.

### La courbe ROC et le ROC-AUC

Si on fait varier le seuil de 1 à 0, on trace pour chaque valeur le point
(1 − spécificité, sensibilité). C'est la **courbe ROC**. Un modèle parfait passe par le
coin haut-gauche (0 fausse alerte, 100 % détectés) ; un modèle au hasard suit la diagonale.
Le **ROC-AUC** est l'aire sous cette courbe : 0,5 = hasard, 1 = parfait. Il mesure la
qualité du **classement**, indépendamment du seuil. C'est pour cela qu'il sert à régler les
hyperparamètres et à choisir le champion.

### Le seuil : pourquoi pas 0,5 ?

Rien ne garantit que 0,5 soit le meilleur seuil : les probabilités d'un modèle ne sont pas
toujours bien calibrées, et le meilleur compromis dépend des données. On choisit le seuil
qui maximise l'**indice de Youden** :

```text
J = sensibilité + spécificité − 1
```

Sur la courbe ROC, c'est le point le plus éloigné de la diagonale. Ce seuil est calculé sur
la **validation**, puis **figé** et appliqué tel quel au test.

### Le choix du champion

Les 6 modèles sont comparés sur leur ROC-AUC de **validation**. Le meilleur devient le
champion : c'est le modèle servi par défaut par l'API. Le test n'intervient pas dans ce
choix.

## Dans le code

- [evaluate.py](../../ml/src/paluscope_ml/evaluate.py) : métriques et `youden_threshold`.
  Le docstring du fichier reprend toutes les formules.
- [train.py](../../ml/src/paluscope_ml/train.py) : seuil sur la validation, évaluation,
  choix du champion (`champion_metric` dans
  [training.yaml](../../ml/configs/training.yaml)).
- `artifacts/models/champion.json` : le champion et la raison du choix.

## Les chiffres réels

Seuils de Youden obtenus sur la validation :

| Modèle | Seuil | ROC-AUC validation |
|---|---|---|
| **Gradient Boosting** ★ | 0,409 | **0,9923** |
| Forêt aléatoire | 0,473 | 0,9915 |
| Régression logistique | 0,511 | 0,9912 |
| SVM | 0,479 | 0,9901 |
| KNN | 0,607 | 0,9875 |
| Arbre de décision | 0,516 | 0,9857 |

Le champion est le Gradient Boosting, à 0,0008 devant la forêt aléatoire.

Sa matrice de confusion sur le test (3 355 cellules, seuil 0,409) :

|  | Prédite parasitée | Prédite saine |
|---|---|---|
| Vraiment parasitée (1 287) | 1 218 | 69 |
| Vraiment saine (2 068) | 68 | 2 000 |

Sensibilité = 1 218 / 1 287 = 0,946 ; spécificité = 2 000 / 2 068 = 0,967.

## À faire soi-même

1. Recalculer à la main la précision du champion avec la matrice ci-dessus
   (réponse : 1 218 / 1 286 ≈ 0,947).
2. Dans Swagger, `GET /api/v1/models/{model_id}` pour le champion : retrouver la matrice
   (`tp`, `fp`, `tn`, `fn`) et le seuil.
3. `POST /api/v1/predictions/cell` : lire `probability_parasitized` et `threshold`, puis
   vérifier la décision.

## Questions de contrôle

<details>
<summary>1. Pourquoi le seuil du champion est-il 0,409 et pas 0,5 ?</summary>

Parce qu'on choisit le seuil qui maximise sensibilité + spécificité − 1 sur la validation
(indice de Youden). Pour ce modèle, ce point est à 0,409.
</details>

<details>
<summary>2. Pourquoi choisir le champion sur la validation et pas sur le test ?</summary>

Si on choisissait sur le test, le score de test du champion serait optimiste : on aurait
sélectionné le modèle qui a eu de la chance sur ces 30 patients.
</details>

<details>
<summary>3. Quelle métrique privilégier pour une aide à la lecture, et pourquoi ?</summary>

La sensibilité : un parasite manqué (FN) peut faire passer un patient malade pour sain, alors
qu'une fausse alerte (FP) coûte seulement une vérification.
</details>
