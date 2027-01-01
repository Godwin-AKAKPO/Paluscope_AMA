// Données de la Phase 3, exportées par web/scripts/export_phase3.py (make phase3-web).
// Fichiers statiques de public/phases/phase3/ : les pages fonctionnent même sans l'API.
import { useQuery } from "@tanstack/react-query";
import type { ReactNode } from "react";
import { Loading } from "../../components/ui";

export const P3 = "/phases/phase3";

export type Scores = {
  tp: number; fp: number; tn: number; fn: number;
  sensitivity: number; specificity: number; precision: number; f1: number; roc_auc: number;
};
type Drift = { ks_parasitized: number; median_nih_parasitized: number; median_other_parasitized: number };
type Point = [number, number, number];
type Crop = { file: string; score: number; device: string };
type Histogram = { edges: number[]; nih: number[]; ouganda: number[] };

export type Phase3Data = {
  model_id: string;
  results: Record<"NIH (test)" | "externe" | "externe normalisé", Scores>;
  by_device: Record<string, Scores & { fields: number }>;
  counts: {
    fields: number; fields_used: number; cells: number;
    per_class: { Uninfected: number; Parasitized: number };
    parasite_cells_annotated: number; parasite_cells_lost: number;
  };
  checks: { sensitivity_at_nih_specificity: number; spot_rate_parasitized: number; auc_with_spot_nih: number; auc_with_spot: number };
  drift: Record<"chrom_area_ratio" | "chrom_a_shift" | "chrom_darkest_z" | "lbp_bin_1", Drift>;
  histograms: Record<"chrom_area_ratio" | "chrom_a_shift", Histogram>;
  n_errors: number;
  explore: {
    n_cells: number;
    n_patients: number;
    axes: { axis: number; variance_ratio: number; eta2_label: number; eta2_patient: number }[];
    kmeans2: { positive_rate: Record<string, number> };
    families: { silhouette: number; groups: { n_patients: number; n_infected: number }[] };
    atypical: {
      n_total: number;
      positive_rate: number;
      test_errors: { groups: Record<string, { n: number; n_atypical: number }> };
    };
  };
  pca: { by_class: Point[]; patients: string[]; by_patient: Point[]; by_dataset: Point[] };
  errors: Record<"missed" | "false_alarm" | "found", Crop[]>;
  fields: { file: string; device: string; n_cells: number; n_parasitized: number }[];
  atypical: { file: string; rank: number; label: number; hint: string }[];
};

/** Affiche le contenu une fois data.json chargé. */
export function WithData({ children }: { children: (d: Phase3Data) => ReactNode }) {
  const q = useQuery({
    queryKey: ["phase3"],
    queryFn: async (): Promise<Phase3Data> => {
      const r = await fetch(`${P3}/data.json`);
      if (!r.ok) throw new Error("Résultats de la Phase 3 introuvables. Lancer : make phase3-web.");
      return r.json();
    },
    staleTime: Infinity,
  });
  if (!q.data) return <Loading error={q.error} isLoading={q.isLoading} />;
  return <>{children(q.data)}</>;
}

/** Nom courant des téléphones (le modèle exact vient des photos). */
export const deviceName = (d: string) => ({ "Redmi 8": "Xiaomi Redmi 8", "SM-G955U": "Samsung SM-G955U" })[d] ?? d;

export const COLORS = { nih: "#4a6b8a", ouganda: "#9e1b32", soft: "#c98a96", grey: "#a8a29e" } as const;
