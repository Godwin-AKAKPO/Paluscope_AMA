# 01 · Le problème et les données

[← Sommaire](README.md) · [Étape suivante →](02_segmentation_et_qualite.md)

## En bref

- On classe l'image d'**une seule cellule** (un globule rouge) : parasitée ou saine.
- Les données viennent du dataset public **NIH** : 27 558 cellules de 200 patients.
- On ne diagnostique **pas** un patient : on aide un lecteur à repérer les cellules suspectes.

## Explication

### Le contexte médical

Le paludisme se diagnostique au microscope : on étale une goutte de sang sur une lame
(**frottis**), on la colore au **Giemsa**, et un microscopiste cherche les globules rouges
qui contiennent un parasite (*Plasmodium*). Le Giemsa colore l'ADN du parasite
(la **chromatine**) en violet foncé : c'est ce que l'œil cherche, et c'est aussi ce que
notre chaîne cherchera (étape 03).

Il existe deux types de frottis :

- **frottis mince** : une seule couche de cellules, on voit chaque globule séparément ;
- **goutte épaisse** : plusieurs couches, plus sensible mais les globules ne sont plus visibles.

La Phase 2 travaille sur des **frottis minces**.

### La tâche exacte

```text
Entrée : image d'UN globule rouge déjà découpé (≈ 130 × 130 pixels)
Sortie : probabilité que ce globule soit parasité, puis une décision
```

C'est une **classification binaire**. La classe « positive » (étiquette 1) est
*Parasitized*, la classe « négative » (étiquette 0) est *Uninfected*.

L'unité est la **cellule**, parce que c'est à ce niveau que le dataset est étiqueté. Mais
la personne qui compte, c'est le **patient** : ses cellules se ressemblent (même lame,
même coloration, même photo). Cette tension entre « unité d'étiquette » et « unité qui
compte » revient à chaque étape : découpage (04), validation croisée (05), intervalles
de confiance (06).

### Le dataset NIH

| | |
|---|---|
| Source | U.S. National Library of Medicine (NIH/NLM) |
| Acquisition | Frottis minces colorés au Giemsa, photographiés avec un smartphone monté sur un microscope (Chittagong Medical College Hospital, Bangladesh) |
| Annotation | Un lecteur expert (MORU, Bangkok) |
| Espèce | *Plasmodium falciparum* |
| Taille | 27 558 images : 13 779 parasitées, 13 779 saines |
| Cohorte | 200 patients : 150 infectés, 50 sains |

Les cellules ont déjà été **détourées** par les auteurs du dataset : chaque image montre un
globule posé sur un **fond noir**.

### D'où vient l'identifiant du patient ?

Il n'y a pas de fichier « patient ». On le lit dans le nom de chaque image :

```text
C100P61ThinF_IMG_20150918_144104_cell_162.png
└──┘└──────────────────────────────┘     └─┘
patient      photo d'origine (champ)      n° de la cellule dans la photo
```

On a vérifié sur les 27 558 fichiers : **200 préfixes `C<n>` distincts**, dont 150 présents
dans les deux classes et 50 seulement dans *Uninfected*. Cela correspond exactement à la
cohorte publiée. Si un nom ne suit pas ce format, le code renvoie `None` :
**on n'invente jamais un identifiant patient**.

À noter : un patient infecté a aussi des cellules **saines** (la plupart de ses globules ne
sont pas parasités). Un patient sain n'a que des cellules saines.

## Dans le code

- [registry.py](../../packages/paluscope_core/src/paluscope_core/registry.py) : lecture du
  nom de fichier (`parse_nih_filename`) et catalogue des datasets (provenance, licence).
- [ml/configs/dataset.yaml](../../ml/configs/dataset.yaml) : dossiers d'images et étiquettes.
- [build_dataset.py](../../ml/src/paluscope_ml/build_dataset.py) : parcourt les images,
  vérifie lisibilité, doublons et conflits d'étiquettes, puis calcule les features.

## Les chiffres réels

Résultat de `make dataset` (274 s sur 4 cœurs) :

| Contrôle | Résultat |
|---|---|
| Images lues | 27 558 |
| Illisibles | 0 |
| Doublons exacts (même empreinte SHA-256) | 0 |
| Même image avec deux étiquettes | 0 |
| Sans identifiant patient | 0 |
| Patients | 200 |
| Taille médiane d'une image | 130 × 130 px (saines), 133 × 133 px (parasitées) |
| Cellules par patient | médiane 85, minimum 65, maximum 702 |

Le nombre de cellules varie beaucoup d'un patient à l'autre (65 à 702). On s'en
souviendra à l'étape 04.

## À faire soi-même

1. Ouvrir quelques images de `data/raw/nih_malaria/Parasitized/` et `Uninfected/`.
   Repérer à l'œil les taches violettes dans les cellules parasitées.
2. Dans Swagger : `GET /api/v1/datasets/nih_malaria`. Retrouver le nombre de patients et
   la provenance.

## Questions de contrôle

<details>
<summary>1. Pourquoi dit-on que PaluScope ne fait pas de diagnostic ?</summary>

Il classe des **cellules**, une par une. Un diagnostic porte sur un **patient** : il faudrait
agréger des centaines de cellules, gérer la goutte épaisse, l'espèce, la parasitémie, et
faire valider l'outil cliniquement. PaluScope est une aide à la lecture, pas un dispositif
médical.
</details>

<details>
<summary>2. Comment connaît-on le patient de chaque cellule ?</summary>

Par le préfixe `C<n>` du nom de fichier. On a vérifié qu'il donne 200 patients, comme la
cohorte publiée. Si le préfixe manque, on renvoie `None` plutôt que d'inventer.
</details>

<details>
<summary>3. Un patient infecté n'a-t-il que des cellules parasitées ?</summary>

Non. Il a des cellules des deux classes. Seuls les 50 patients sains n'ont qu'une classe.
Ce détail compte pour le découpage (étape 04).
</details>
