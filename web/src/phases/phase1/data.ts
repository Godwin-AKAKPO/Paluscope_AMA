// Données de la Phase 1, exportées depuis le dépôt PaluScope par
// web/scripts/export_phases.py (rapports, échantillons, features). Fichiers statiques
// servis depuis public/phases/phase1/ : la page fonctionne même sans l'API.
import { useQuery } from "@tanstack/react-query";

export const P1 = "/phases/phase1";

export type DuplicatePair = {
  image_a: string;
  category_a: string;
  image_b: string;
  category_b: string;
  hamming_distance: number;
  mad: number;
};

export type Phase1Data = {
  summary: {
    total_raw_images: number;
    total_cleaned_images: number;
    total_rejected_images: number;
    total_corrupted_files: number;
    parasitized_cleaned: number;
    uninfected_cleaned: number;
    raw_metrics: { mean_sharpness: number; mean_contrast: number };
    cleaned_metrics: { mean_sharpness: number; mean_contrast: number };
  };
  /** [largeur, hauteur, 1 = parasitée / 0 = saine] */
  dims: [number, number, number][];
  duplicates: { pairs: DuplicatePair[]; exact_file_duplicate_groups: number; exact_pixel_duplicate_groups: number };
  rejected: { filename: string; quality_notes: string; pct_underexposed: number; width: number; height: number; category: string }[];
  normalization: { name: string; hist: { orig: number[][]; norm: number[][] } }[];
  candidates: { name: string; rows: Record<string, number | string>[] }[];
  split_report: { train_count?: number; val_count?: number; test_count?: number };
};

export type Phase1Features = {
  n_rows: number;
  n_cols: number;
  feature_cols: string[];
  foreground_ratio: number[];
  values: Record<string, (number | null)[]>;
  head_cols: string[];
  head: Record<string, number | string | null>[];
};

async function getJson<T>(path: string): Promise<T> {
  const r = await fetch(path);
  if (!r.ok) throw new Error(`Fichier introuvable : ${path}. Lancer web/scripts/export_phases.py.`);
  return r.json();
}

export function usePhase1Data() {
  return useQuery({ queryKey: ["phase1", "data"], queryFn: () => getJson<Phase1Data>(`${P1}/data.json`), staleTime: Infinity });
}

export function usePhase1Features() {
  return useQuery({ queryKey: ["phase1", "features"], queryFn: () => getJson<Phase1Features>(`${P1}/features.json`), staleTime: Infinity });
}

/** Valeurs par défaut utilisées par app.py quand le rapport manque. */
export function totals(d?: Phase1Data) {
  const s = d?.summary;
  const raw = s?.total_raw_images ?? 27560;
  const clean = s?.total_cleaned_images ?? 27541;
  const rejected = s?.total_rejected_images ?? 19;
  const corrupt = s?.total_corrupted_files ?? 2;
  return { raw, clean, rejected, corrupt, defective: rejected - corrupt };
}

/** Couleurs des classes, reprises dans tous les graphiques de la Phase 1. */
export const CLASS_COLORS = { Parasitized: "#9e1b32", Uninfected: "#4a6b8a" } as const;
