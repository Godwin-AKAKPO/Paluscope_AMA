// Les critères d'évaluation de la Phase 2, tels que le cahier des charges les nomme :
// précision, sensibilité, spécificité, F1, ROC-AUC (la matrice de confusion a sa
// propre vue). L'exactitude (accuracy) est renvoyée par l'API mais n'est pas dans la
// liste du cahier des charges : elle n'est pas affichée ici.
//
// Chaque critère a une définition courte, reprise de docs/comprendre/phase2/criteres.md,
// affichée sous son graphique.
import type { Metrics } from "../api/client";

export type CriterionKey = keyof Pick<
  Metrics,
  "precision" | "sensitivity" | "specificity" | "f1" | "roc_auc"
>;

export const CRITERIA: { key: CriterionKey; label: string; definition: string }[] = [
  {
    key: "sensitivity",
    label: "Sensibilité (rappel)",
    definition:
      "Parmi les cellules réellement parasitées, part que le modèle détecte. VP / (VP + FN).",
  },
  {
    key: "specificity",
    label: "Spécificité",
    definition: "Parmi les cellules réellement saines, part que le modèle déclare saines. VN / (VN + FP).",
  },
  {
    key: "precision",
    label: "Précision",
    definition:
      "Parmi les cellules déclarées parasitées, part qui l'est vraiment. VP / (VP + FP). Dépend de la proportion de parasitées.",
  },
  {
    key: "f1",
    label: "F1",
    definition: "Moyenne harmonique de la précision et de la sensibilité : élevé seulement si les deux le sont.",
  },
  {
    key: "roc_auc",
    label: "ROC-AUC",
    definition:
      "Probabilité qu'une cellule parasitée reçoive un score plus haut qu'une cellule saine. Ne dépend pas du seuil.",
  },
];
