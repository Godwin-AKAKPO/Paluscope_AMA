// Les « hooks » de données : chaque composant demande ce dont il a besoin, et
// TanStack Query s'occupe du reste (appel unique partagé, cache, état de chargement,
// erreur). Deux composants qui demandent la même model card ne déclenchent qu'un appel.
import { useMutation, useQueries, useQuery } from "@tanstack/react-query";
import { api } from "./client";

/** Liste des modèles (résumé + métriques de test). */
export function useModels() {
  return useQuery({ queryKey: ["models"], queryFn: api.listModels });
}

/**
 * Toutes les model cards détaillées (courbes ROC, CV, importances…).
 * On part de la liste, puis on charge chaque card en parallèle.
 * Les cards sont renvoyées dans l'ordre de la liste.
 */
export function useModelCards() {
  const list = useModels();
  const ids = list.data?.models.map((m) => m.model_id) ?? [];
  const cards = useQueries({
    queries: ids.map((id) => ({ queryKey: ["model", id], queryFn: () => api.getModel(id) })),
  });
  const isLoading = list.isLoading || cards.some((c) => c.isLoading);
  const error = list.error ?? cards.find((c) => c.error)?.error ?? null;
  const data = cards.every((c) => c.data) && ids.length ? cards.map((c) => c.data!) : undefined;
  return { list: list.data, cards: data, isLoading, error };
}

/** Rapport du dataset (découpage par patient, comptages). */
export function useDataset(datasetId: string) {
  return useQuery({ queryKey: ["dataset", datasetId], queryFn: () => api.getDataset(datasetId) });
}

/** Analyse d'une cellule : une « mutation », car on envoie un fichier (POST). */
export function usePredictCell() {
  return useMutation({
    mutationFn: ({ file, modelId }: { file: File; modelId?: string }) =>
      api.predictCell(file, modelId),
  });
}

/** État de l'API (bandeau en haut de page). */
export function useHealth() {
  return useQuery({ queryKey: ["health"], queryFn: api.health, refetchInterval: 15_000 });
}
