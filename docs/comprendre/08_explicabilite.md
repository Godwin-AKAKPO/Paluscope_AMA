# 08 · Ce qui pèse dans la décision

[← Étape précédente](07_lire_les_resultats.md) · [Sommaire](README.md) · [Étape suivante →](09_choix_et_limites.md)

## En bref

- On mesure l'**importance native** de chaque feature : elle est propre à l'algorithme
  (coefficients pour la régression logistique, impureté de Gini pour les arbres).
- Les trois modèles qui en ont une disent la même chose : **la chromatine porte le
  signal**, ce qui est cohérent avec la biologie.
- Les importances ne se comparent qu'**au sein d'un même modèle**.

## Explication

### L'importance native

Le cahier des charges demande une chaîne **lisible** (section 6). L'importance native
permet de vérifier sur quoi un modèle s'appuie. Elle dépend du type de modèle :

| Modèle | Importance native | Lecture |
|---|---|---|
| Régression logistique | Coefficient \|w\| de chaque feature standardisée | Signe + : pousse vers « parasitée » ; grand \|w\| : forte influence |
| Arbre, forêt | Diminution moyenne de l'impureté de Gini apportée par la feature (somme = 1) | Part du « tri » des classes faite par cette feature |
| KNN, SVM, Gradient Boosting (version histogramme) | Aucune | Ces algorithmes ne fournissent pas d'importance native |

Le champion (Gradient Boosting) n'a donc pas d'importance native. On s'appuie sur les trois
modèles qui en ont une, et dont les performances sont proches de la sienne (fiche 07).

### L'impureté de Gini, en une phrase

À chaque nœud, un arbre pose une question, par exemple « `chrom_a_shift` ≤ 5 ? », qui sépare les
cellules en deux groupes. Plus les groupes obtenus sont « purs » (que des parasitées d'un
côté, que des saines de l'autre), plus la question est utile. L'importance d'une feature
est la part totale de ce gain de pureté qu'elle apporte, sur tous les nœuds où elle est
utilisée.

## Dans le code

- [explain.py](../../ml/src/paluscope_ml/explain.py) : `native_importances`.
- [train.py](../../ml/src/paluscope_ml/train.py) : l'importance native est enregistrée dans
  la model card de chaque modèle (`importances.native`, `null` quand elle n'existe pas).

## Les chiffres réels

| Modèle | Features en tête |
|---|---|
| Forêt aléatoire | `chrom_sat_shift` 0,25 · `chrom_a_shift` 0,25 · `chrom_area_ratio` 0,14 · les 6 premières sont toutes des `chrom_` |
| Arbre de décision | `chrom_a_shift` **0,91** à lui seul, puis `chrom_area_ratio`, `geom_solidity` |
| Régression logistique | `hist_gray_p05` · `chrom_a_shift` · `grad_mag_std` · `chrom_area_ratio` · `chrom_darkest_z` |

### Comment lire ces chiffres

- **L'arbre de décision** fait 91 % de son tri avec une seule feature, `chrom_a_shift` (la
  couleur des taches par rapport au reste de la cellule). C'est la question la plus utile,
  et il la pose en premier.
- **La forêt aléatoire** répartit l'importance sur plusieurs features de chromatine : chaque
  arbre ne voit qu'une partie des features à chaque nœud, donc des features qui décrivent
  les mêmes taches se partagent le travail.
- **La régression logistique** mélange plusieurs familles : `hist_gray_p05` (les pixels les
  plus sombres de la cellule) et `grad_mag_std` (les contours internes) décrivent aussi, à
  leur façon, la présence de taches sombres.

### Pourquoi c'est rassurant

Si les modèles s'appuyaient surtout sur la taille de l'image, la luminosité globale ou le
fond, ce serait le signe qu'ils ont appris un **raccourci** propre au dataset. Ici ils
s'appuient sur la **chromatine**, exactement ce que regarde un microscopiste. C'est
l'intérêt d'une chaîne explicable : on peut vérifier que le modèle a raison **pour de bonnes
raisons**.

## À faire soi-même

1. Dans Swagger, `GET /api/v1/models/{model_id}` pour la forêt aléatoire : lire
   `importances.native.values` et compter les features `chrom_` parmi les 10 premières.
2. Même route pour la régression logistique : regarder le champ `signed_value`. Quelles
   features poussent vers « saine » (signe −) ?
3. Même route pour le Gradient Boosting : vérifier que `importances.native` vaut `null`.

## Questions de contrôle

<details>
<summary>1. Pourquoi le Gradient Boosting n'a-t-il pas d'importance ?</summary>

La version utilisée (`HistGradientBoostingClassifier`) ne fournit pas d'importance native.
</details>

<details>
<summary>2. Peut-on comparer 0,25 (forêt) et un coefficient de 1,5 (régression logistique) ?</summary>

Non. Ce ne sont pas les mêmes mesures (part du tri de Gini contre coefficient sur des features
standardisées). On ne compare les importances qu'au sein d'un même modèle.
</details>

<details>
<summary>3. Pourquoi est-il rassurant que la chromatine domine ?</summary>

Parce que c'est la signature biologique du parasite. Le modèle a raison pour de bonnes raisons,
et non grâce à un artefact du dataset.
</details>
