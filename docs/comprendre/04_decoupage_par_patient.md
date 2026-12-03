# 04 · Le découpage par patient

[← Étape précédente](03_features.md) · [Sommaire](README.md) · [Étape suivante →](05_entrainement.md)

## En bref

- Les données sont coupées en trois : **train** (apprendre), **validation** (choisir),
  **test** (mesurer à la fin).
- On coupe **par patient** : toutes les cellules d'un patient vont dans la même partition.
- Sinon le score est gonflé par une **fuite de données**.

## Explication

### Les trois partitions et leur rôle

| Partition | Rôle | Qui la regarde ? |
|---|---|---|
| **Train** | Apprendre les paramètres des modèles et régler les hyperparamètres (validation croisée, étape 05) | Les algorithmes |
| **Validation** | Fixer le seuil de décision et choisir le champion (étape 06) | Nos décisions |
| **Test** | Mesurer la performance finale | Personne avant la fin |

La règle d'or : **le test n'intervient dans aucune décision**. Dès qu'on choisit quelque
chose en regardant le test (un modèle, un seuil, une feature), le score de test devient
optimiste et ne mesure plus rien.

### Pourquoi couper par patient ?

Les cellules d'un même patient se ressemblent : même lame, même coloration, même photo,
même éclairage. Si on mélange les cellules au hasard :

```text
Patient C100 : 300 cellules ─┬─► 210 en train
                             └─► 90 en test   ◄── « presque déjà vues »
```

Le modèle peut alors reconnaître la **lame** au lieu du **parasite**, et le score de test
est trop beau. C'est une **fuite de données** : de l'information du test a fuité dans le
train. Ce score ne dit rien de la question qui compte : *que fait le modèle sur un nouveau
patient ?*

En coupant par patient, le test contient **30 personnes que le modèle n'a jamais vues**.

### La stratification

Les 50 patients sains n'ont que des cellules saines. Si le hasard les plaçait tous dans le
train, le test n'aurait aucun patient sain. On sépare donc les patients en deux **strates**
(infectés / sains) et on découpe chaque strate selon les mêmes proportions (70 / 15 / 15) :

| Strate | Train | Validation | Test |
|---|---|---|---|
| 150 patients infectés | 106 | 22 | 22 |
| 50 patients sains | 34 | 8 | 8 |
| **Total** | **140** | **30** | **30** |

La graine aléatoire (42) rend ce découpage **reproductible** : relancer `make dataset`
donne exactement les mêmes partitions.

### Le contrôle anti-fuite

Après le découpage, `find_leaked_groups` liste les patients présents dans plus d'une
partition. Cette liste doit **toujours** être vide. Elle est enregistrée dans le manifest
du dataset.

## Dans le code

- [splitting.py](../../packages/paluscope_core/src/paluscope_core/splitting.py) :
  `grouped_split` (découpage stratifié) et `find_leaked_groups` (contrôle).
- [ml/configs/dataset.yaml](../../ml/configs/dataset.yaml) : colonne de groupe
  (`patient_id`), ratios et graine.
- `data/processed/nih_malaria/manifest.json`, section `split` : le résultat.

## Les chiffres réels

| | Train | Validation | Test |
|---|---|---|---|
| Patients | 140 | 30 | 30 |
| Cellules | 19 736 | 4 467 | 3 355 |
| Part de cellules parasitées | 51,2 % | 53,6 % | 38,4 % |
| Patients partagés avec une autre partition | 0 | 0 | 0 |

Pourquoi la part de cellules parasitées est-elle plus basse dans le test ? On découpe des
**patients**, pas des cellules, et les patients n'ont pas tous le même nombre de cellules
(de 65 à 702). Ce n'est pas une erreur, mais il faut s'en souvenir pour lire la précision
et le F1, qui dépendent de cette proportion (étape 06).

## À faire soi-même

1. Dans Swagger : `GET /api/v1/datasets/nih_malaria`, section `split`. Vérifier que
   `leaked_groups` est vide.

## Questions de contrôle

<details>
<summary>1. Qu'est-ce qu'une fuite de données, ici ?</summary>

Avoir des cellules d'un même patient dans le train et dans le test. Le modèle est alors
évalué sur des cellules qui ressemblent à celles qu'il a apprises, et le score est gonflé.
</details>

<details>
<summary>2. Pourquoi stratifier ?</summary>

Pour que chaque partition contienne des patients infectés et des patients sains. Sans cela,
le hasard pourrait laisser le test sans patient sain.
</details>

<details>
<summary>3. À quoi sert la validation, si on a déjà le test ?</summary>

À prendre les décisions (seuil, champion) sans toucher au test. Le test reste ainsi une
mesure non biaisée de la performance finale.
</details>

<details>
<summary>4. Pourquoi 38 % de cellules parasitées dans le test et pas 50 % ?</summary>

On répartit des patients, qui n'ont pas tous le même nombre de cellules. La proportion de
cellules suit donc les patients tirés.
</details>
