// L'application : un en-tête (nom, navigation, état de l'API) et la page choisie.
// La navigation est volontairement simple (un état React, pas de routeur) : trois
// pages suffisent pour l'instant. La page choisie est gardée dans l'adresse (#resultats)
// pour qu'un rechargement ou un lien partagé ouvre la bonne page.
import { useEffect, useState } from "react";
import { useHealth } from "./api/hooks";
import { AnalyzePage } from "./pages/AnalyzePage";
import { DataPage } from "./pages/DataPage";
import { ResultsPage } from "./pages/ResultsPage";

const PAGES = {
  resultats: { label: "Résultats des modèles", Component: ResultsPage },
  donnees: { label: "Données", Component: DataPage },
  analyser: { label: "Analyser une cellule", Component: AnalyzePage },
} as const;
type PageKey = keyof typeof PAGES;

const fromHash = (): PageKey => {
  const h = window.location.hash.slice(1);
  return h in PAGES ? (h as PageKey) : "resultats";
};

function ApiStatus() {
  const { data, error } = useHealth();
  const ok = data?.status === "ok";
  return (
    <span className="pill" title={error ? String(error) : undefined}>
      <i className="dot" style={{ background: ok ? "var(--good)" : "var(--critical)" }} />
      {ok ? `API connectée · ${data.models_available} modèles` : error ? "API injoignable" : "Connexion…"}
    </span>
  );
}

export function App() {
  const [page, setPage] = useState<PageKey>(fromHash);
  useEffect(() => {
    const onHash = () => setPage(fromHash());
    window.addEventListener("hashchange", onHash);
    return () => window.removeEventListener("hashchange", onHash);
  }, []);

  const { Component } = PAGES[page];
  return (
    <>
      <header className="app-header">
        <div className="app-header-inner">
          <span className="brand">PaluScope<small>Phase 2</small></span>
          <nav className="nav">
            {(Object.keys(PAGES) as PageKey[]).map((k) => (
              <a key={k} href={`#${k}`} className="tab" aria-current={k === page ? "page" : undefined}
                 style={{ textDecoration: "none" }}>
                {PAGES[k].label}
              </a>
            ))}
          </nav>
          <ApiStatus />
        </div>
      </header>
      <main>
        <Component />
      </main>
    </>
  );
}
