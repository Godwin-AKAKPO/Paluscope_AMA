# Comprendre PaluScope Phase 2, étape par étape

Ce dossier explique **ce qui a été fait**, **pourquoi**, et **comment lire les résultats**.
Il suit l'ordre dans lequel la chaîne a été construite : chaque étape s'appuie sur la
précédente.

```text
Image d'une cellule ─► segmentation ─► contrôle qualité ─► 78 features ─► modèle ─► seuil ─► décision
       (01)               (02)              (02)               (03)       (05)      (06)      (10)
                          découpage par patient (04) · évaluation et choix (06, 07, 08, 09)
```

## Les étapes

| # | Étape | Question à laquelle elle répond |
|---|---|---|
| 01 | [Le problème et les données](01_probleme_et_donnees.md) | Que cherche-t-on à prédire, et à partir de quoi ? |
| 02 | [Segmentation et contrôle qualité](02_segmentation_et_qualite.md) | Comment isoler la cellule et savoir si l'image est exploitable ? |
| 03 | [Les 78 features](03_features.md) | Comment une image devient-elle une ligne de nombres ? |
| 04 | [Le découpage par patient](04_decoupage_par_patient.md) | Comment évaluer honnêtement, sans fuite de données ? |
| 05 | [L'entraînement des 6 modèles](05_entrainement.md) | Comment chaque modèle a-t-il été réglé ? |
| 06 | [Seuil, champion, métriques](06_seuil_champion_metriques.md) | Comment passe-t-on d'une probabilité à une décision, et comment mesure-t-on la qualité ? |
| 07 | [Lire les résultats](07_lire_les_resultats.md) | Que disent vraiment les chiffres obtenus ? |
| 08 | [Ce qui pèse dans la décision](08_explicabilite.md) | Sur quoi les modèles s'appuient-ils ? |
| 09 | [Les choix et leurs limites](09_choix_et_limites.md) | Pourquoi ces choix, et qu'est-ce qui reste à prouver ? |
| 10 | [L'API](10_api.md) | Que se passe-t-il quand on envoie une image ? |
| ★ | [Les critères d'évaluation, un par un](criteres.md) | Que veut dire exactement chaque critère (sensibilité, ROC-AUC, matrice de confusion…) ? |

## Comment utiliser ces fiches

Chaque fiche a la même structure :

- **En bref** : l'idée en trois lignes.
- **Explication** : le raisonnement, avec les formules quand elles aident.
- **Dans le code** : les fichiers où cela se passe.
- **Les chiffres réels** : ce qu'on a obtenu sur le dataset NIH.
- **À faire soi-même** : une manipulation pour vérifier (Swagger ou code).
- **Questions de contrôle** : si vous savez y répondre, passez à la suite. Les réponses
  sont repliées sous chaque question.

Pour les manipulations, lancer l'API (`make api`) puis ouvrir http://localhost:8000/docs.

Tous les chiffres viennent du run `run_20261129_135559` (features version `2.0.0`,
graine 42). Après un nouvel entraînement, ils peuvent changer légèrement.

## Pour aller plus loin

- [../architecture.md](../architecture.md) : organisation du code et choix techniques.
- [../api.md](../api.md) : guide d'utilisation de l'API.
- [../experiments/2026-11-29_phase2_baseline_nih.md](../experiments/2026-11-29_phase2_baseline_nih.md) :
  le compte rendu complet de l'expérience.
