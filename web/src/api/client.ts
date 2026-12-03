// Le client HTTP : la seule porte entre le frontend et l'API PaluScope.
//
// Tous les appels passent par `request`, qui :
//   1. préfixe le chemin par /api/v1 (le proxy de Vite le renvoie vers FastAPI) ;
//   2. lit la réponse en JSON ;
//   3. transforme une erreur de l'API en `ApiError`, avec son `code` stable
//      (ex. UNSUPPORTED_IMAGE), pour que l'interface affiche un message clair.
//
// Les types (`components["schemas"][...]`) sont générés depuis l'OpenAPI de l'API
// par `npm run gen:api`. Si l'API change, on régénère et TypeScript signale ce
// qui ne correspond plus.
import type { components } from "./schema";

type Schemas = components["schemas"];

// Les formes de données utilisées par l'interface, sous des noms courts.
export type ModelList = Schemas["ModelListResponse"];
export type ModelSummary = Schemas["ModelSummary"];
export type ModelCard = Schemas["ModelCardResponse"];
export type Metrics = Schemas["ClassificationMetrics"];
export type DatasetDetail = Schemas["DatasetDetailResponse"];
export type CellAnalysis = Schemas["CellAnalysisResponse"];
export type Health = Schemas["HealthResponse"];

const BASE = "/api/v1";

/** Erreur renvoyée par l'API, au format {"error": {code, message, details}}. */
export class ApiError extends Error {
  constructor(
    public status: number,
    public code: string,
    message: string,
  ) {
    super(message);
  }
}

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  let response: Response;
  try {
    response = await fetch(`${BASE}${path}`, init);
  } catch {
    // Le réseau a échoué : l'API n'est probablement pas lancée.
    throw new ApiError(0, "API_UNREACHABLE", "L'API ne répond pas. Lancer `make api`.");
  }
  const body = await response.json().catch(() => null);
  if (!response.ok) {
    const err = body?.error;
    throw new ApiError(
      response.status,
      err?.code ?? "HTTP_ERROR",
      err?.message ?? `Erreur HTTP ${response.status}`,
    );
  }
  return body as T;
}

export const api = {
  health: () => request<Health>("/health"),
  listModels: () => request<ModelList>("/models"),
  getModel: (modelId: string) => request<ModelCard>(`/models/${encodeURIComponent(modelId)}`),
  getDataset: (datasetId: string) =>
    request<DatasetDetail>(`/datasets/${encodeURIComponent(datasetId)}`),

  /** Analyse complète d'une image de cellule (multipart, champ `file`). */
  predictCell: (file: File, modelId?: string) => {
    const form = new FormData();
    form.append("file", file);
    const query = modelId ? `?model_id=${encodeURIComponent(modelId)}` : "";
    return request<CellAnalysis>(`/predictions/cell${query}`, { method: "POST", body: form });
  },
};
