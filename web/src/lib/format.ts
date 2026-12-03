// Mise en forme des nombres, à la française (virgule décimale, espace des milliers).

const nf = (digits: number) =>
  new Intl.NumberFormat("fr-FR", { minimumFractionDigits: digits, maximumFractionDigits: digits });

/** 0.9897904 → "0,990" (3 décimales par défaut, comme dans la documentation). */
export const fmt = (x: number | null | undefined, digits = 3) =>
  x == null ? "—" : nf(digits).format(x);

/** 0.3836 → "38,4 %" */
export const pct = (x: number | null | undefined, digits = 1) =>
  x == null ? "—" : `${nf(digits).format(x * 100)} %`;

/** 19736 → "19 736" */
export const int = (x: number | null | undefined) =>
  x == null ? "—" : new Intl.NumberFormat("fr-FR").format(x);
