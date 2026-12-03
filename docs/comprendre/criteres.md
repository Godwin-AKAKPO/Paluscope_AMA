# Les critères d'évaluation, un par un

[← Sommaire](README.md)

Cette fiche explique **exactement** ce que veut dire chaque critère utilisé dans les
résultats de la Phase 2. Le cahier des charges (section 8, page 3) demande, pour la
classification : **Precision, Recall/Sensitivity, Specificity, F1, ROC-AUC et matrice de
confusion**.

Pour chaque critère :

- **Ce que ça veut dire** : en mots simples ;
- **Comment on l'obtient** : le calcul, fait avec nos propres chiffres ;
- **Comment lire la valeur** : ce qui est bon, moyen ou mauvais ;
- **Piège** : l'erreur d'interprétation à éviter.

Les exemples utilisent le **champion (Gradient Boosting) sur le test** : 3 355 cellules de
30 patients, dont 1 287 parasitées et 2 068 saines, seuil 0,409.

---

## 0. Le point de départ : score, seuil et décision

Pour chaque cellule, le modèle ne dit pas « parasitée » ou « saine ». Il donne un **score**
entre 0 et 1, la probabilité estimée que la cellule soit parasitée. Exemple : 0,87.

Pour obtenir une **décision**, on compare ce score à un **seuil** :

```text
score ≥ seuil  →  « parasite suspecté »
score < seuil  →  « aucun parasite détecté »
```

Certains critères jugent les **décisions** (ils dépendent du seuil). D'autres jugent les
**scores** eux-mêmes (ils ne dépendent pas du seuil). C'est la distinction la plus
importante de cette fiche.

| Critère | Juge… | Dépend du seuil ? |
|---|---|---|
| Matrice de confusion, sensibilité, spécificité, précision, F1, exactitude | les décisions | Oui |
| ROC-AUC | les scores | Non |

---

## 1. La matrice de confusion : VP, FN, FP, VN

**Ce que ça veut dire.** Une fois le seuil appliqué, chaque cellule tombe dans une des
quatre cases :

|  | Le modèle dit « parasitée » | Le modèle dit « saine » |
|---|---|---|
| **La cellule est parasitée** | **VP**, vrai positif : parasite trouvé | **FN**, faux négatif : parasite **manqué** |
| **La cellule est saine** | **FP**, faux positif : **fausse alerte** | **VN**, vrai négatif : cellule saine bien reconnue |

« Positif » veut dire « le modèle a signalé un parasite ». « Vrai » ou « faux » dit si le
modèle avait raison.

**Nos chiffres (champion, test).**

|  | Dit « parasitée » | Dit « saine » | Total |
|---|---|---|---|
| Parasitée | VP = 1 218 | FN = 69 | 1 287 |
| Saine | FP = 68 | VN = 2 000 | 2 068 |

Tous les critères des sections 2 à 6 se calculent avec ces quatre nombres.

**Piège.** FN et FP n'ont pas la même gravité. Un FN, c'est un parasite que personne ne
verra si le lecteur fait confiance à l'outil. Un FP, c'est une cellule saine que le lecteur
devra regarder pour rien.

---

## 2. Sensibilité (Recall)

**Ce que ça veut dire.** Parmi toutes les cellules **vraiment parasitées**, quelle part le
modèle a-t-il **trouvée** ? C'est la capacité à ne pas rater de parasite.
Autres noms : rappel, *recall*, taux de vrais positifs (TPR).

**Comment on l'obtient.**

```text
Sensibilité = VP / (VP + FN) = 1 218 / (1 218 + 69) = 1 218 / 1 287 = 0,946
```

**Comment lire la valeur.** 0,946 veut dire : sur 100 cellules parasitées, le modèle en
signale environ 95 et en manque environ 5. 1 = aucun parasite manqué. Pour une aide au
dépistage, c'est le critère le plus important.

**Piège.** Une sensibilité de 1 est facile à obtenir : il suffit de tout déclarer
« parasitée » (seuil à 0). Elle ne veut rien dire seule : il faut toujours la lire avec la
spécificité.

---

## 3. Spécificité

**Ce que ça veut dire.** Parmi toutes les cellules **vraiment saines**, quelle part le
modèle a-t-il **reconnue comme saine** ? C'est la capacité à ne pas donner de fausse alerte.

**Comment on l'obtient.**

```text
Spécificité = VN / (VN + FP) = 2 000 / (2 000 + 68) = 2 000 / 2 068 = 0,967
```

**Comment lire la valeur.** 0,967 veut dire : sur 100 cellules saines, environ 97 sont
laissées tranquilles et environ 3 déclenchent une fausse alerte.

**Piège.** Symétrique de la sensibilité : tout déclarer « sain » donne une spécificité de 1.
Sensibilité et spécificité tirent en sens inverse : baisser le seuil augmente l'une et
diminue l'autre.

---

## 4. Précision (valeur prédictive positive)

**Ce que ça veut dire.** Quand le modèle **lance une alerte**, à quelle fréquence a-t-il
**raison** ? C'est la fiabilité d'une alerte.

**Comment on l'obtient.**

```text
Précision = VP / (VP + FP) = 1 218 / (1 218 + 68) = 1 218 / 1 286 = 0,947
```

**Comment lire la valeur.** Sur 100 alertes, environ 95 sont de vraies cellules parasitées.

**Piège.** La précision dépend de la **proportion de cellules parasitées** dans les données.
Avec le même modèle, si les cellules parasitées étaient beaucoup plus rares (cas réel :
souvent moins de 1 % des globules d'un patient), la précision s'effondrerait, car les
fausses alertes deviendraient nombreuses par rapport aux vrais parasites. Notre test
contient 38 % de cellules parasitées, la validation 54 % : leurs précisions ne se comparent
pas directement.

---

## 5. F1

**Ce que ça veut dire.** Un seul nombre qui résume **précision et sensibilité** ensemble.
Il n'est élevé que si les deux sont élevées.

**Comment on l'obtient.** C'est leur moyenne **harmonique** :

```text
F1 = 2 × Précision × Sensibilité / (Précision + Sensibilité)
   = 2 × 0,947 × 0,946 / (0,947 + 0,946) = 0,947
```

La moyenne harmonique punit les déséquilibres : avec une précision de 1 et une sensibilité
de 0,1, la moyenne simple donnerait 0,55, le F1 donne 0,18.

**Comment lire la valeur.** Comme une note globale de la classe « parasitée », entre 0 et 1.

**Piège.** Le F1 ignore complètement les VN (les cellules saines bien reconnues), et il
hérite de la dépendance de la précision à la proportion de cellules parasitées.

---

## 6. Exactitude

Ce critère n'est pas dans la liste du cahier des charges, mais le code le calcule.

**Ce que ça veut dire.** Part de **toutes** les cellules correctement classées.

**Comment on l'obtient.**

```text
Exactitude = (VP + VN) / total = (1 218 + 2 000) / 3 355 = 0,959
```

**Piège.** L'exactitude trompe quand une classe est rare. Si 99 % des cellules étaient
saines, un modèle qui répond toujours « saine » aurait 99 % d'exactitude… et ne trouverait
aucun parasite. C'est pourquoi on ne l'utilise pas pour choisir les modèles.

---

## 7. ROC-AUC

**Ce que ça veut dire.** On prend au hasard **une cellule parasitée** et **une cellule
saine**. Le ROC-AUC est la probabilité que le modèle donne un **score plus élevé à la
parasitée**. Il mesure donc si le modèle **range** bien les cellules, les parasitées
au-dessus des saines, **sans choisir de seuil**.

**Comment on l'obtient.** Deux façons équivalentes :

1. *Par les paires* : comparer les scores de toutes les paires (parasitée, saine). Dans
   notre test : 1 287 × 2 068 = 2 661 516 paires. Le ROC-AUC est la part des paires où la
   parasitée a le score le plus élevé.
2. *Par la courbe ROC* : on fait varier le seuil de 1 à 0 et, pour chaque valeur, on place
   le point (part de fausses alertes, sensibilité), c'est-à-dire (1 − spécificité,
   sensibilité). Le ROC-AUC est l'**aire sous cette courbe**.

**Comment lire la valeur.**

| ROC-AUC | Signification |
|---|---|
| 0,5 | Le modèle range au hasard (pile ou face) |
| 0,7 – 0,8 | Correct |
| 0,8 – 0,9 | Bon |
| > 0,9 | Très bon |
| 1 | Toutes les parasitées ont un score plus élevé que toutes les saines |

Notre champion : **0,990**. Sur 100 paires (une parasitée, une saine) tirées au hasard, le
modèle range correctement la parasitée au-dessus dans **99** cas.

**Pourquoi c'est notre critère principal.** Il ne dépend ni du seuil ni de la proportion de
cellules parasitées. On peut donc comparer des modèles avant même d'avoir choisi leur
seuil, et comparer validation et test.

**Piège.** Un excellent ROC-AUC ne garantit pas de bonnes **décisions** : si le seuil est mal
choisi, la sensibilité peut être mauvaise. Il dit que le modèle **sait ranger**, pas qu'il
**coupe au bon endroit**.

---

## 8. Seuil de décision et indice de Youden

**Ce que ça veut dire.** Le seuil est la valeur de score à partir de laquelle on déclare
« parasite suspecté ». L'**indice de Youden** est la règle qu'on a utilisée pour le choisir.

**Comment on l'obtient.** Pour chaque seuil possible, sur la **validation**, on calcule :

```text
J = Sensibilité + Spécificité − 1
```

On garde le seuil qui donne le plus grand J. Pour le champion : seuil **0,409**, avec en
validation une sensibilité de 0,959 et une spécificité de 0,972, donc J = 0,931.

J vaut 0 pour un modèle au hasard et 1 pour un modèle parfait. Sur la courbe ROC, c'est le
point le plus éloigné de la diagonale.

**Piège.** Youden donne autant de poids à un parasite manqué qu'à une fausse alerte. En
dépistage, on voudrait souvent privilégier la sensibilité (voir la
[fiche 09](09_choix_et_limites.md)).

---

## 9. ROC-AUC CV, val, test : le même critère à trois moments

**Ce que ça veut dire.** Les trois colonnes calculent le **même** ROC-AUC, mais sur des
patients différents, à trois moments du protocole.

| Colonne | Sur quels patients | Quand | À quoi ça sert |
|---|---|---|---|
| **CV** (validation croisée) | Les 140 patients du train, découpés en 5 groupes. On entraîne sur 4 groupes et on mesure sur le 5ᵉ, cinq fois de suite, puis on fait la moyenne | Pendant le réglage | Choisir les hyperparamètres de chaque modèle |
| **val** (validation) | 30 autres patients, jamais vus pendant l'entraînement | Après l'entraînement | Choisir le seuil et le champion |
| **test** | 30 derniers patients, jamais utilisés pour aucune décision | À la toute fin | **Rapporter** la performance |

**Comment lire les valeurs.** Champion : CV **0,990** (± 0,007 entre les 5 groupes), val
**0,992**, test **0,990**.

- Les trois sont proches : le modèle se comporte pareil sur des patients différents.
- Le « ± 0,007 » de la CV est l'écart-type entre les 5 groupes de patients : selon le
  groupe, le ROC-AUC varie d'environ 0,007 autour de la moyenne. Cela donne un ordre de
  grandeur de la variation due aux patients, utile pour juger si deux modèles sont vraiment
  différents.

**Piège.** Seul le chiffre de **test** mesure honnêtement la performance attendue sur de
nouveaux patients. La CV et la val ont servi à prendre des décisions : elles sont
légèrement optimistes par construction, puisqu'on a gardé ce qui y marchait le mieux.

---

## Résumé en une phrase par critère

| Critère | En une phrase |
|---|---|
| Matrice de confusion | Le décompte des parasites trouvés, manqués, des fausses alertes et des cellules saines reconnues |
| Sensibilité (Recall) | Part des parasites trouvés |
| Spécificité | Part des cellules saines laissées tranquilles |
| Précision | Part des alertes qui sont justes |
| F1 | Note commune de la précision et de la sensibilité |
| ROC-AUC | Probabilité de ranger une parasitée au-dessus d'une saine, sans seuil |
| Exactitude (hors cahier des charges) | Part de toutes les cellules bien classées (trompeuse si une classe est rare) |
| Seuil (Youden) | Score à partir duquel on signale, choisi pour équilibrer sensibilité et spécificité |
| CV / val / test | Le même critère mesuré sur trois groupes de patients, pour trois usages |
