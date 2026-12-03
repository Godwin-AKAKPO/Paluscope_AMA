// Petits outils pour dessiner des graphiques en SVG, sans bibliothèque.

/** Échelle linéaire : transforme une valeur du domaine [d0, d1] en position [r0, r1]. */
export function linear([d0, d1]: [number, number], [r0, r1]: [number, number]) {
  const f = (v: number) => r0 + ((v - d0) / (d1 - d0)) * (r1 - r0);
  /** Opération inverse : position → valeur (utile pour suivre la souris). */
  f.invert = (p: number) => d0 + ((p - r0) / (r1 - r0)) * (d1 - d0);
  return f;
}

/** Graduations régulières entre a et b, avec un pas donné. */
export function ticks(a: number, b: number, step: number): number[] {
  const out: number[] = [];
  for (let v = a; v <= b + step / 1e6; v += step) out.push(Math.round(v * 1e6) / 1e6);
  return out;
}

/**
 * Interpolation sur une courbe ROC : TPR à un FPR donné.
 * Les points sont triés par FPR croissant (c'est le cas dans les model cards).
 */
export function tprAt(fpr: number[], tpr: number[], x: number): number {
  for (let i = 1; i < fpr.length; i++) {
    if (fpr[i] >= x) {
      const span = fpr[i] - fpr[i - 1];
      if (span === 0) return tpr[i];
      return tpr[i - 1] + ((x - fpr[i - 1]) / span) * (tpr[i] - tpr[i - 1]);
    }
  }
  return tpr[tpr.length - 1];
}
