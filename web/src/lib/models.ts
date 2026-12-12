// Une couleur fixe par algorithme : la couleur suit le modèle, jamais son rang.
// Elle est donc la même dans tous les graphiques, quel que soit l'ordre d'affichage.
// Les couleurs sont des variables CSS (--series-1…6, voir styles.css), avec des
// valeurs distinctes en mode clair et sombre, vérifiées pour les daltonismes.

export const ORDER = [
  "gradient_boosting",
  "random_forest",
  "logistic_regression",
  "svm",
  "knn",
  "decision_tree",
];

/** "random_forest-20261129_135559" → "random_forest" */
export const algoKey = (modelId: string) => modelId.replace(/-\d{8}_\d{6}$/, "");

/** Couleur CSS d'un modèle. Un algorithme inconnu prend une couleur neutre. */
export function modelColor(modelId: string): string {
  const i = ORDER.indexOf(algoKey(modelId));
  return i >= 0 ? `var(--series-${i + 1})` : "var(--text-secondary)";
}
