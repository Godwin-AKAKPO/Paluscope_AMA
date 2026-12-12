// Point d'entrée : monte l'application React dans <div id="root"> (index.html).
// QueryClientProvider rend TanStack Query disponible dans tous les composants.
//
// Deux routes :
//   /        la landing page publique (src/pages/HomePage.tsx)
//   /projet  le contenu détaillé : le tableau de bord des résultats (src/App.tsx)
import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { StrictMode, Suspense, lazy } from "react";
import { createRoot } from "react-dom/client";
import { BrowserRouter, Navigate, Route, Routes } from "react-router-dom";
import { HomePage } from "./pages/HomePage";
import "./index.css";

// Le tableau de bord n'est chargé que lorsqu'on ouvre /projet : la landing reste légère.
const App = lazy(() => import("./App").then((m) => ({ default: m.App })));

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
      <BrowserRouter>
        <Routes>
          <Route path="/" element={<HomePage />} />
          <Route
            path="/projet"
            element={
              <Suspense fallback={null}>
                <App />
              </Suspense>
            }
          />
          <Route path="*" element={<Navigate to="/" replace />} />
        </Routes>
      </BrowserRouter>
    </QueryClientProvider>
  </StrictMode>,
);
