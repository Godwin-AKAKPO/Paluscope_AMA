// L'application « projet » : bandeau en haut (logo, onglets des sous-sections de la
// phase, état de l'API), barre des phases collée à gauche, et la page choisie. La page est gardée dans l'adresse (#phase0, #resultats…)
// pour qu'un rechargement ou un lien partagé ouvre la bonne page.
//
// Phase 0 et Phase 1 reproduisent les apps Streamlit de ces phases (dossier phases/).
// Phase 2 : les pages Résultats, Données et Analyser une cellule, inchangées.
// Phase 3 : quatre pages de résultats (scripts/export_phase3.py) et un essai du découpage (API).
// Phases 4 à 6 : une page « À venir ».
import { ArrowLeft, Menu, X } from "lucide-react";
import { Link } from "react-router-dom";
import { useEffect, useRef, useState } from "react";
import { useHealth } from "./api/hooks";
import { useRevealCards } from "./hooks/useRevealCards";
import { Logo } from "./components/landing/Logo";
import { timeline } from "./data/content";
import { AnalyzePage } from "./pages/AnalyzePage";
import { DataPage } from "./pages/DataPage";
import { ResultsPage } from "./pages/ResultsPage";
import { comingSoonPage } from "./phases/ComingSoon";
import { AppNav, Pager, PhaseTabs, type PhaseDef } from "./phases/navigation";
import { Phase0Page, Phase0Provider, Phase0SidebarPanel } from "./phases/phase0";
import { Phase1Candidates } from "./phases/phase1/Candidates";
import { Phase1Cleaning } from "./phases/phase1/Cleaning";
import { Phase1SidebarPanel } from "./phases/phase1/common";
import { Phase1Dataset } from "./phases/phase1/Dataset";
import { Phase1Features } from "./phases/phase1/Features";
import { Phase1Images } from "./phases/phase1/Images";
import { Phase1Normalization } from "./phases/phase1/Normalization";
import { Phase3Errors } from "./phases/phase3/Errors";
import { Phase3Explore } from "./phases/phase3/Explore";
import { Phase3Result } from "./phases/phase3/Result";
import { Phase3Try } from "./phases/phase3/TrySegmentation";
import { Phase3Uganda } from "./phases/phase3/Uganda";

const PHASES: PhaseDef[] = [
  {
    id: 0,
    title: "Vision classique",
    Panel: Phase0SidebarPanel,
    pages: [{ key: "phase0", label: "Lecture d'un frottis", Component: Phase0Page }],
  },
  {
    id: 1,
    title: "Données et features",
    Panel: Phase1SidebarPanel,
    pages: [
      { key: "p1-images", label: "1. Images", Component: Phase1Images },
      { key: "p1-nettoyage", label: "2. Nettoyage", Component: Phase1Cleaning },
      { key: "p1-normalisation", label: "3. Normalisation couleur", Component: Phase1Normalization },
      { key: "p1-candidats", label: "4. Patches et candidats", Component: Phase1Candidates },
      { key: "p1-features", label: "5. Features", Component: Phase1Features },
      { key: "p1-dataset", label: "6. Dataset", Component: Phase1Dataset },
    ],
  },
  {
    id: 2,
    title: "ML supervisé",
    pages: [
      { key: "donnees", label: "Données", Component: DataPage },
      { key: "resultats", label: "Résultats des modèles", Component: ResultsPage },
      { key: "analyser", label: "Analyser une cellule", Component: AnalyzePage },
    ],
  },
  {
    id: 3,
    title: "Non supervisé et robustesse",
    pages: [
      { key: "phase3", label: "Le résultat", Component: Phase3Result },
      { key: "p3-explorer", label: "1. Explorer NIH", Component: Phase3Explore },
      { key: "p3-ouganda", label: "2. Photos d'Ouganda", Component: Phase3Uganda },
      { key: "p3-erreurs", label: "3. Dérive et erreurs", Component: Phase3Errors },
      { key: "p3-essayer", label: "Essayer le découpage", Component: Phase3Try },
    ],
  },
  // Phases suivantes : visibles et cliquables, avec une page « À venir ».
  ...timeline.phases
    .filter((p) => p.id > 3)
    .map((p) => ({ id: p.id, title: p.title, pages: [{ key: `phase${p.id}`, label: "À venir", Component: comingSoonPage(p.id) }] })),
];

const ALL_PAGES = PHASES.flatMap((p) => p.pages);
const DEFAULT_PAGE = "phase0";

const fromHash = (): string => {
  const h = window.location.hash.slice(1);
  return ALL_PAGES.some((p) => p.key === h) ? h : DEFAULT_PAGE;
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
  const [page, setPage] = useState<string>(fromHash);
  const [menuOpen, setMenuOpen] = useState(false); // tiroir sur petit écran
  const [collapsed, setCollapsed] = useState(() => localStorage.getItem("paluscope.nav") === "collapsed");
  useEffect(() => {
    const onHash = () => {
      setPage(fromHash());
      window.scrollTo({ top: 0 });
    };
    window.addEventListener("hashchange", onHash);
    return () => window.removeEventListener("hashchange", onHash);
  }, []);
  useEffect(() => localStorage.setItem("paluscope.nav", collapsed ? "collapsed" : "open"), [collapsed]);

  // Tiroir ouvert : Échap le ferme, et la page derrière ne défile pas.
  useEffect(() => {
    if (!menuOpen) return;
    const onKey = (e: KeyboardEvent) => e.key === "Escape" && setMenuOpen(false);
    window.addEventListener("keydown", onKey);
    document.body.style.overflow = "hidden";
    return () => {
      window.removeEventListener("keydown", onKey);
      document.body.style.overflow = "";
    };
  }, [menuOpen]);
  const main = useRef<HTMLElement>(null);
  useRevealCards(main);

  const phase = PHASES.find((p) => p.pages.some((pg) => pg.key === page))!;
  const { Component } = phase.pages.find((pg) => pg.key === page)!;
  const Panel = phase.Panel;
  return (
    <Phase0Provider>
      <header className="app-header">
        <div className="app-header-inner">
          <button type="button" className="btn menu-toggle" aria-expanded={menuOpen} aria-label="Afficher les phases"
                  onClick={() => setMenuOpen((v) => !v)}>
            {menuOpen ? <X size={16} /> : <Menu size={16} />}
          </button>
          <Link to="/" className="brand" title="Retour à la page d'accueil">
            <Logo />
            <small>Tableau de bord</small>
          </Link>
          <PhaseTabs phase={phase} current={page} />
          <ApiStatus />
          <Link to="/" className="btn" style={{ display: "inline-flex", alignItems: "center", gap: 6, textDecoration: "none", fontSize: "0.85rem" }}>
            <ArrowLeft size={15} aria-hidden="true" />
            Accueil
          </Link>
        </div>
      </header>
      <div className={`shell${collapsed ? " collapsed" : ""}`}>
        <AppNav phases={PHASES} currentPhase={phase} collapsed={collapsed} open={menuOpen}
                onToggleCollapse={() => setCollapsed((v) => !v)} onNavigate={() => setMenuOpen(false)} />
        {menuOpen && <div className="appnav-backdrop" onClick={() => setMenuOpen(false)} />}
        <div className={`content${Panel ? " with-aside" : ""}`}>
          <main ref={main}>
            <Component key={page} />
            <Pager phases={PHASES} current={page} />
          </main>
          {Panel && (
            <aside className={`phase-aside phase-aside-${phase.id}`} aria-label={`Réglages de la phase ${phase.id}`}>
              <Panel />
            </aside>
          )}
        </div>
      </div>
    </Phase0Provider>
  );
}
