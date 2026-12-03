# 03 · Les 78 features

[← Étape précédente](02_segmentation_et_qualite.md) · [Sommaire](README.md) · [Étape suivante →](04_decoupage_par_patient.md)

## En bref

- Chaque image devient **une ligne de 78 nombres** (les *features*), répartis en
  **8 familles** : forme, couleur, histogramme, textures (2), gradients (2), chromatine.
- Chaque feature a un **sens** qu'on peut expliquer : c'est ce qui rend la chaîne
  explicable.
- La même fonction calcule les features à l'entraînement **et** dans l'API.

## Explication

### Pourquoi des features explicites ?

Un modèle de Machine Learning classique (régression logistique, forêt…) ne lit pas une
image : il lit un **tableau de nombres**. Il faut donc décrire chaque cellule par des
mesures. On choisit des mesures **interprétables** : on peut dire à un biologiste « le
modèle regarde la surface des taches sombres », ce qu'on ne peut pas dire des millions de
poids d'un réseau de neurones. L'étape 09 discute ce choix.

### Les 8 familles

| Famille | Nb | Ce qu'elle mesure | Exemples |
|---|---|---|---|
| `geom_` | 8 | La **forme** du masque | aire, périmètre, circularité 4πA/P², excentricité, solidité (aire / enveloppe convexe) |
| `color_` | 22 | La **couleur** moyenne et sa dispersion, en RGB, HSV et L\*a\*b\* | `color_lab_a_mean`, `color_sat_std`, ratios R/(G+B) |
| `hist_` | 6 | La **distribution** des niveaux de gris | percentiles 5, 50, 95, écart interquartile, asymétrie, aplatissement |
| `glcm_` | 10 | La **texture** : comment les niveaux de gris voisins se ressemblent (Haralick) | contraste, homogénéité, énergie, corrélation, à 1 et 3 pixels |
| `lbp_` | 11 | Les **motifs locaux** (bord, coin, point, zone plate) | histogramme de 10 motifs + entropie |
| `grad_` | 3 | La **force des contours internes** (gradient de Sobel) | moyenne, écart-type, percentile 95 |
| `hog_` | 9 | L'**orientation des contours** (HOG) | part des contours dans 8 directions + dispersion |
| `chrom_` | 9 | Les **taches de chromatine** trouvées à l'étape 02 | nombre de taches, surface relative, décalage de couleur |

Total : 8 + 22 + 6 + 10 + 11 + 3 + 9 + 9 = **78**.

### La famille clé : la chromatine

Elle résume la détection de l'étape 02 en 9 nombres :

| Feature | Sens |
|---|---|
| `chrom_n_blobs` | Nombre de taches sombres |
| `chrom_area_ratio` | Surface des taches / surface de la cellule |
| `chrom_largest_ratio` | Surface de la plus grande tache / surface de la cellule |
| `chrom_darkest_z` | De combien d'écarts-types robustes le point le plus sombre s'écarte du globule. Définie même sans tache |
| `chrom_l_contrast` | Clarté médiane de la cellule − clarté moyenne des taches |
| `chrom_a_shift` | Couleur a\* des taches − a\* de la cellule (axe vert ↔ rouge/magenta) |
| `chrom_b_shift` | Couleur b\* des taches − b\* de la cellule (axe bleu ↔ jaune) |
| `chrom_sat_shift` | Saturation des taches − saturation de la cellule |
| `chrom_l_robust_sigma` | Hétérogénéité de la clarté dans la cellule (σ̂) |

Quand il n'y a aucune tache, les écarts de couleur valent 0 par convention.

### Deux détails mathématiques

- **La teinte est un angle.** La moyenne arithmétique de 350° et 10° donne 180° (cyan) au
  lieu de 0° (rouge). On calcule donc une **moyenne circulaire** : on fournit au modèle
  `cos` et `sin` moyens, qui n'ont pas de « saut » entre 359° et 0°.
- **Le fond ne doit pas créer de texture.** Avant GLCM et LBP, on recadre sur la cellule
  et on remplace le fond par la valeur médiane de la cellule. Sinon le bord noir créerait
  une « texture » artificielle.

### Une seule fonction, une version

`extract_features` est appelée par la construction du dataset **et** par l'API. Toute
modification du calcul impose d'incrémenter `FEATURE_VERSION` (actuellement `2.0.0`) :
chaque modèle enregistre la version avec laquelle il a été entraîné, et l'API refuse de
servir un modèle dont la version ne correspond pas (erreur `MODEL_INCOMPATIBLE`).

Enfin, toute valeur non finie (NaN, ±∞) est remplacée par 0 et comptée : scikit-learn ne
reçoit jamais de NaN.

## Dans le code

- [features/extractor.py](../../packages/paluscope_core/src/paluscope_core/features/extractor.py) :
  la fonction unique et `FEATURE_VERSION`.
- Une famille par fichier : [geometric.py](../../packages/paluscope_core/src/paluscope_core/features/geometric.py),
  [colorimetric.py](../../packages/paluscope_core/src/paluscope_core/features/colorimetric.py),
  [texture.py](../../packages/paluscope_core/src/paluscope_core/features/texture.py),
  [gradients.py](../../packages/paluscope_core/src/paluscope_core/features/gradients.py),
  [chromatin.py](../../packages/paluscope_core/src/paluscope_core/features/chromatin.py).
  Chaque fichier commence par l'explication de ses formules.

## Les chiffres réels

Valeur **médiane** de quelques features sur les 27 558 cellules :

| Feature | Saines | Parasitées | Lecture |
|---|---|---|---|
| `chrom_n_blobs` | 0 | 2 | Les cellules parasitées ont des taches |
| `chrom_area_ratio` | 0 | 0,020 | Les taches couvrent ~2 % de la cellule |
| `chrom_darkest_z` | 1,8 | 10,1 | Le point le plus sombre est 5 fois plus « extrême » |
| `chrom_a_shift` | 0 | 22,4 | Les taches tirent fortement vers le magenta |
| `chrom_sat_shift` | 0 | 0,27 | Les taches sont plus saturées |
| `color_lab_a_std` | 2,0 | 4,9 | Couleur plus dispersée dans la cellule |
| `grad_mag_std` | 0,027 | 0,073 | Contours internes plus variés |
| `geom_area` | 12 478 px | 12 571 px | La taille ne distingue presque pas les classes |

Autre chiffre utile : **85 % des cellules saines n'ont aucune tache**, contre **4 % des
parasitées**. Les 15 % de cellules saines avec tache (débris, reflets, plaquettes) sont
exactement les cas difficiles pour le modèle.

## À faire soi-même

1. Dans Swagger, `POST /api/v1/predictions/cell` avec `include_features = true`, sur une
   cellule parasitée puis une saine. Comparer `chrom_n_blobs`, `chrom_a_shift`,
   `chrom_darkest_z`.
2. `GET /api/v1/features` : la liste des 78 features, rangées par famille.

## Questions de contrôle

<details>
<summary>1. Combien de familles, et laquelle porte la signature du parasite ?</summary>

8 familles. La famille `chrom_` décrit directement les taches sombres colorées par le Giemsa :
c'est la signature biologique du parasite.
</details>

<details>
<summary>2. Pourquoi ne pas faire la moyenne arithmétique de la teinte ?</summary>

La teinte est un angle : 350° et 10° sont proches (rouge) mais leur moyenne arithmétique
donne 180° (cyan). On utilise la moyenne circulaire (cos et sin moyens).
</details>

<details>
<summary>3. À quoi sert FEATURE_VERSION ?</summary>

À garantir qu'un modèle reçoit des features calculées exactement comme à son entraînement.
Si le calcul change, la version change, et l'API refuse les anciens modèles.
</details>

<details>
<summary>4. Pourquoi l'aire seule ne suffit-elle pas à classer ?</summary>

Les médianes sont presque identiques (12 478 contre 12 571 px). Dans le dataset NIH
(*P. falciparum*), le parasite ne change presque pas la taille du globule.
</details>
