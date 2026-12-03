// Point d'entrée : monte l'application React dans <div id="root"> (index.html).
// QueryClientProvider rend TanStack Query disponible dans tous les composants.
import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { StrictMode } from "react";
import { createRoot } from "react-dom/client";
import { App } from "./App";
import "./styles.css";

const queryClient = new QueryClient({
  defaultOptions: {
    // Les résultats d'entraînement changent rarement : inutile de les recharger
    // à chaque retour sur l'onglet. Une erreur n'est retentée qu'une fois.
    queries: { staleTime: 60_000, retry: 1, refetchOnWindowFocus: false },
  },
});

createRoot(document.getElementById("root")!).render(
  <StrictMode>
    <QueryClientProvider client={queryClient}>
      <App />
    </QueryClientProvider>
  </StrictMode>,
);
