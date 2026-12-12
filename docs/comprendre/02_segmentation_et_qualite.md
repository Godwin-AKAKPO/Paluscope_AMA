# 02 · Segmentation et contrôle qualité

[← Étape précédente](01_probleme_et_donnees.md) · [Sommaire](README.md) · [Étape suivante →](03_features.md)

## En bref

- **Segmenter** = construire un masque qui dit, pixel par pixel, « cellule » ou « fond ».
- Toutes les mesures se font **sur la cellule seule**, jamais sur le fond noir.
- Le **contrôle qualité** (QC) dit si l'image est exploitable : `ACCEPTABLE`, `WARNING` ou
  `REJECTED`. Une image rejetée n'est **pas** une image négative.

## Explication

### Pourquoi segmenter ?

Dans les images NIH, le fond noir occupe **25 à 35 %** de l'image. Si on calcule la
luminosité ou le contraste sur toute l'image, on mesure surtout… la taille du fond. C'est
l'erreur de la Phase 1 : elle trouvait une « sous-exposition de 28 % » et un contraste de
Michelson toujours égal à 1, parce que le fond noir était compté.

### Le masque de la cellule

Le code regarde d'abord le **bord** de l'image :

| Bord de l'image | Méthode | Principe |
|---|---|---|
| Plus de 50 % de pixels noirs | `black_background` (cas NIH) | cellule = pixels dont le gris est ≥ 0,04 |
| Clair | `otsu` | le seuil d'Otsu sépare l'histogramme en deux classes ; la cellule est la classe sombre |
| Masque < 5 % de l'image | `full_image` | segmentation jugée ratée : on prend toute l'image et on le signale |

Puis trois nettoyages :

1. **ouverture** morphologique (érosion puis dilatation) : supprime les petits points isolés ;
2. **remplissage des trous** : l'intérieur clair du globule reste dans le masque ;
3. **plus grande composante connexe** : on ne garde qu'une cellule.

### Le masque de la chromatine

C'est la deuxième segmentation, à l'intérieur de la cellule : on cherche les **taches
nettement plus sombres** que le reste du globule. On travaille sur la clarté **L\*** de
l'espace couleur L\*a\*b\* (0 = noir, 100 = blanc).

```text
m  = médiane de L* dans la cellule
σ̂  = 1,4826 × MAD        (MAD = médiane des |L* − m|)
pixel de chromatine  ⟺  L* < m − max(3·σ̂ ; 8)
```

Pourquoi ces choix :

- **Médiane et MAD** plutôt que moyenne et écart-type : les taches elles-mêmes sont des
  valeurs extrêmes. Avec la moyenne, elles déplaceraient le seuil qui sert à les trouver.
  La médiane, elle, ne bouge presque pas.
- **1,4826** rend la MAD comparable à un écart-type pour des données gaussiennes.
- **Seuil adapté à chaque cellule** : la coloration varie d'une lame à l'autre ; un seuil
  fixe serait trop strict sur une lame claire et trop large sur une lame foncée.
- **Écart minimal de 8 unités L\*** : dans une cellule très uniforme, σ̂ ≈ 0 et le moindre
  bruit passerait le seuil.
- On **érode** d'abord le masque (4 % du diamètre) : le liseré du globule est naturellement
  sombre et serait pris pour de la chromatine.
- Les taches de moins de **3 pixels** sont ignorées (bruit).

### Le contrôle qualité

Six mesures, toutes calculées sur les pixels de la cellule (gris entre 0 et 1) :

| Mesure | Définition | Ce qu'elle détecte |
|---|---|---|
| `sharpness` | Variance du Laplacien à l'intérieur de la cellule | Le flou (peu de détails ⇒ Laplacien ≈ 0 partout) |
| `brightness` | Moyenne du gris | Une cellule trop sombre ou trop claire |
| `contrast_rms` | Écart-type du gris | Une image délavée |
| `contrast_michelson` | (P99 − P1) / (P99 + P1) | Contraste robuste (percentiles au lieu de min et max) |
| `pct_overexposed` | % de pixels > 0,95 | Zones « brûlées » |
| `pct_underexposed` | % de pixels < 0,05 | Zones « bouchées » |

Chaque mesure a deux seuils : un seuil d'alerte (`WARNING`) et un seuil de rejet
(`REJECTED`). Par exemple, netteté : rejet sous 2, alerte sous 4. Une cellule de moins de
400 pixels (≈ 20 × 20) est rejetée.

**Règle déontologique** : une image `REJECTED` n'est ni positive ni négative. L'API renvoie
`NON_INTERPRETABLE` et ne calcule aucune probabilité (étape 10).

### L'incident du QC biaisé

Premier réglage : seuil d'alerte de contraste à 0,025. Sur 800 cellules, il signalait
**48 % des cellules saines contre 2,5 % des parasitées**. Pourquoi ? Une cellule saine est
uniforme, donc peu contrastée ; une cellule parasitée contient des taches, donc plus de
contraste. Le QC était devenu **corrélé à l'étiquette** : il « prédisait » la classe au lieu
de juger la prise de vue.

Correction : les seuils ont été placés **sous la plage normale** du dataset (contraste :
alerte 0,009, rejet 0,005 ; plage normale P1 ≈ 0,011, médiane ≈ 0,037). Le QC ne signale
plus que de vraies anomalies.

Leçon générale : un filtre placé avant le modèle peut introduire un biais. Il faut toujours
vérifier sa répartition **par classe**.

## Dans le code

- [segmentation.py](../../packages/paluscope_core/src/paluscope_core/segmentation.py) :
  `segment_cell` et `detect_chromatin`, avec tous les paramètres en tête de fichier.
- [quality.py](../../packages/paluscope_core/src/paluscope_core/quality.py) : mesures,
  seuils (`QualityThresholds`) et règles de décision.
- [color.py](../../packages/paluscope_core/src/paluscope_core/color.py) : conversions vers
  le gris, HSV et L\*a\*b\*.

## Les chiffres réels

Sur les 27 558 cellules :

| | ACCEPTABLE | WARNING | REJECTED |
|---|---|---|---|
| Parasitées (13 779) | 13 778 | 1 | 0 |
| Saines (13 779) | 13 762 | 17 | 0 |

Aucune image rejetée, et les alertes ne sont plus liées à la classe de façon gênante
(18 sur 27 558).

## À faire soi-même

1. Dans Swagger, `POST /api/v1/quality` avec une image du dossier `Parasitized`. Lire
   `metrics` : netteté, luminosité, contraste, méthode de segmentation.
2. Recommencer avec une photo quelconque (pas une cellule). Observer `segmentation_method`
   (`otsu` ou `full_image`) et les raisons renvoyées.

## Questions de contrôle

<details>
<summary>1. Pourquoi ne pas calculer les mesures sur l'image entière ?</summary>

Parce que le fond noir (25 à 35 % de l'image) fausse toutes les statistiques : la
luminosité et le contraste reflètent alors la taille du fond, pas la cellule.
</details>

<details>
<summary>2. Pourquoi la médiane et la MAD pour détecter la chromatine ?</summary>

Les taches sont des valeurs extrêmes. Elles déplaceraient une moyenne et gonfleraient un
écart-type, donc le seuil qui sert à les trouver. La médiane et la MAD y résistent.
</details>

<details>
<summary>3. Qu'est-ce qui n'allait pas dans le premier réglage du QC ?</summary>

Il signalait surtout les cellules saines (48 % contre 2,5 %), parce qu'une cellule saine est
naturellement peu contrastée. Le QC dépendait de l'étiquette, ce qui est un biais : il ne doit
dépendre que de la qualité de la prise de vue.
</details>

<details>
<summary>4. Une image REJECTED est-elle une cellule saine ?</summary>

Non. On ne peut rien conclure sur elle. L'API répond `NON_INTERPRETABLE`, sans probabilité.
</details>
