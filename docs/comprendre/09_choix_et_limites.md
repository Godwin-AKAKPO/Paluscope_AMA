# 09 · Les choix et leurs limites

[← Étape précédente](08_explicabilite.md) · [Sommaire](README.md) · [Étape suivante →](10_api.md)

## En bref

- Chaque choix important de la Phase 2 a une **raison** et une **alternative**, résumées
  ci-dessous.
- Les résultats ont des **limites** connues : un seul dataset, des cellules déjà découpées,
  des étiquettes d'un seul lecteur.
- Quelques améliorations restent possibles dans le cadre de la Phase 2.

## Les choix, leur raison, leur alternative

| Choix | Pourquoi | Alternative | Ce qu'on perdrait ou gagnerait |
|---|---|---|---|
| **Features explicites + ML classique** | C'est ce que demande la Phase 2 : une chaîne lisible (étape 08), rapide, qui fonctionne bien avec ~20 000 exemples | — | — |
| **Découpage par patient** | Mesurer la performance sur de nouvelles personnes (étape 04) | Découpage aléatoire par cellule | Scores plus élevés mais faux, à cause de la fuite |
| **ROC-AUC comme critère de choix** | Ne dépend pas du seuil ; robuste au déséquilibre des classes | Exactitude, F1 | L'exactitude et le F1 dépendent du seuil et de la proportion de cellules parasitées |
| **Seuil de Youden sur la validation** | Équilibre sensibilité et spécificité, sans toucher au test | Seuil fixe 0,5 ; seuil visant une sensibilité minimale (ex. 0,98) | Pour un outil de dépistage, viser une **sensibilité cible** serait plus adapté médicalement, au prix de plus de fausses alertes |
| **Champion choisi sur la validation** | Le test reste non biaisé | Choisir sur le test | Score optimiste, non reproductible |
| **Gradient Boosting champion** | Meilleur ROC-AUC de validation, 14 × plus rapide que la forêt | Forêt aléatoire | Performance équivalente ; la forêt fournit une importance native |
| **Contrôle qualité avant le modèle** | Ne pas prédire sur une image inexploitable | Pas de QC | Des prédictions sur des images floues ou vides, présentées comme fiables |

## Les limites

### 1. Un seul dataset

Toutes les images viennent du dataset NIH : un seul hôpital, un seul type d'appareil
(smartphone sur microscope), une seule coloration. Les chiffres obtenus valent pour ces
conditions. Plusieurs features en dépendent :

- les features de **couleur** changent avec la coloration et la caméra ;
- les features de **forme** sont en **pixels** : elles changent avec le grossissement et la
  résolution.

### 2. Pas d'étape « candidats »

Le cahier des charges décrit la chaîne **Image → candidats → features → classificateur**.
Dans NIH, les cellules ont déjà été détourées par les auteurs du dataset : chaque image est
déjà un candidat. PaluScope ne fait donc pas lui-même la détection des candidats sur une
photo de frottis entière.

### 3. Les étiquettes ont une incertitude inconnue

Chaque cellule a été étiquetée par **un seul lecteur expert**. Certaines des 137 erreurs du
champion (69 FN, 68 FP) sont peut-être des erreurs d'annotation. On ne peut pas le savoir
sans une seconde lecture.

### 4. 30 patients de test

Le test contient 30 patients. Les écarts entre modèles (au plus 0,012 de ROC-AUC) sont du
même ordre que la variation entre plis de validation croisée (± 0,007) : on ne peut pas
affirmer qu'un modèle est nettement meilleur qu'un autre (fiche 07).

### 5. Des grilles à élargir

Le meilleur réglage du KNN (`k=51`) et du SVM (`gamma=0.003`) est au bord de la grille
testée (étape 05). Leurs performances sont peut-être sous-estimées.

### 6. Une dépréciation à corriger

`SVC(probability=True)` est déprécié dans scikit-learn 1.9 et sera supprimé en 1.11. Il faut
migrer vers `CalibratedClassifierCV(SVC(), ensemble=False)`.

## Améliorations possibles en Phase 2

1. **Élargir les grilles** du KNN (`k` > 51) et du SVM (`gamma` < 0,003).
2. **Migrer la calibration du SVM** vers `CalibratedClassifierCV`.
3. **Étudier un seuil à sensibilité cible** (par exemple 0,98 sur la validation) et mesurer
   son coût en fausses alertes.

## Questions de contrôle

<details>
<summary>1. Pourquoi les features de forme dépendent-elles des conditions de prise de vue ?</summary>

Elles sont mesurées en pixels. Un autre microscope ou une autre caméra change le grossissement
et la résolution, donc l'aire et le périmètre, sans que la cellule ait changé.
</details>

<details>
<summary>2. Le seuil de Youden est-il le meilleur choix médical ?</summary>

Pas forcément. Il équilibre sensibilité et spécificité. Pour un dépistage, on préférerait
souvent garantir une sensibilité élevée, quitte à accepter plus de fausses alertes.
</details>

<details>
<summary>3. Pourquoi PaluScope n'a-t-il pas d'étape « candidats » ?</summary>

Parce que les images NIH sont déjà des cellules découpées une par une : chaque image est un
candidat. La détection des candidats sur une photo de frottis entière n'a pas été faite.
</details>

<details>
<summary>4. Quelles améliorations restent possibles sans sortir de la Phase 2 ?</summary>

Élargir les grilles du KNN et du SVM, migrer la calibration du SVM, et étudier un seuil
visant une sensibilité cible.
</details>
