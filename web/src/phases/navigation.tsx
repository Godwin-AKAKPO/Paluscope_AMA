// Navigation du tableau de bord, sur le modèle des applications web :
//   - en haut, le bandeau (logo, onglets des sous-sections de la phase choisie,
//     état de l'API, retour à l'accueil) ;
//   - à gauche, collée au bord de l'écran, une barre verticale avec UNE entrée par
//     phase (0 à 6) ; on peut la replier pour ne garder que les icônes ;
//   - en bas de page, « Précédent / Suivant » pour avancer dans le parcours.
import {
  BrainCircuit, ChevronLeft, ChevronRight, Database, Layers, Microscope, Network, Rocket, Target,
  type LucideIcon,
} from "lucide-react";
import { useEffect, useRef, type ComponentType, type ReactNode } from "react";
import { timeline } from "../data/content";

export type PageDef = { key: string; label: string; Component: ComponentType };
export type PhaseDef = {
  id: number;
  title: string;
  pages: PageDef[];
  /** Réglages ou informations propres à la phase, affichés à droite du contenu. */
  Panel?: ComponentType;
};

const ICONS: LucideIcon[] = [Microscope, Database, BrainCircuit, Network, Target, Layers, Rocket];
const statusOf = (id: number) => timeline.phases.find((p) => p.id === id)?.status ?? "a_venir";

export function AppNav(props: {
  phases: PhaseDef[];
  currentPhase: PhaseDef;
  collapsed: boolean;
  open: boolean;
  onToggleCollapse: () => void;
  onNavigate: () => void;
}) {
  return (
    <aside className={`appnav${props.open ? " open" : ""}`} aria-label="Phases du projet">
      <button type="button" className="appnav-collapse" onClick={props.onToggleCollapse}
              aria-label={props.collapsed ? "Déplier la barre de navigation" : "Replier la barre de navigation"}>
        {props.collapsed ? <ChevronRight size={15} /> : <ChevronLeft size={15} />}
      </button>
      <nav className="appnav-list">
        {props.phases.map((ph) => {
          const Icon = ICONS[ph.id] ?? Layers;
          const status = statusOf(ph.id);
          const active = ph === props.currentPhase;
          return (
            <a key={ph.id} href={`#${ph.pages[0].key}`} onClick={props.onNavigate} title={`Phase ${ph.id} · ${ph.title}`}
               className={`appnav-item${active ? " active" : ""}${status === "termine" ? "" : " later"}`}
               aria-current={active ? "page" : undefined}>
              <Icon size={20} strokeWidth={1.8} aria-hidden />
              <span className="appnav-text">
                <small>Phase {ph.id}{status === "termine" ? "" : status === "en_cours" ? " · en cours" : " · à venir"}</small>
                {ph.title}
              </span>
            </a>
          );
        })}
      </nav>
    </aside>
  );
}

/** Les sous-sections de la phase en cours, en onglets horizontaux. */
export function PhaseTabs(props: { phase: PhaseDef; current: string }) {
  // Sur téléphone les onglets défilent : on amène celui de la page ouverte à l'écran.
  const nav = useRef<HTMLElement>(null);
  useEffect(() => {
    const el = nav.current;
    const tab = el?.querySelector<HTMLElement>('[aria-current="page"]');
    if (!el || !tab) return;
    const offset = tab.getBoundingClientRect().left - el.getBoundingClientRect().left + el.scrollLeft;
    el.scrollTo({ left: offset - (el.clientWidth - tab.clientWidth) / 2, behavior: "smooth" });
  }, [props.current]);
  return (
    <nav ref={nav} className="nav" aria-label={`Sections de la phase ${props.phase.id}`}>
      {props.phase.pages.map((pg) => (
        <a key={pg.key} href={`#${pg.key}`} className="tab" aria-current={pg.key === props.current ? "page" : undefined}>
          {pg.label}
        </a>
      ))}
    </nav>
  );
}

/** Liens vers la page précédente et la suivante, dans l'ordre du parcours. */
export function Pager(props: { phases: PhaseDef[]; current: string }) {
  const flat = props.phases.flatMap((ph) => ph.pages.map((pg) => ({ ...pg, phase: ph.id })));
  const i = flat.findIndex((p) => p.key === props.current);
  const prev = flat[i - 1];
  const next = flat[i + 1];
  const link = (p: (typeof flat)[number], dir: "prev" | "next"): ReactNode => (
    <a href={`#${p.key}`} className={`pager-link ${dir}`}>
      {dir === "prev" && <ChevronLeft size={18} aria-hidden />}
      <span>
        <small>{dir === "prev" ? "Précédent" : "Suivant"} · Phase {p.phase}</small>
        {p.label}
      </span>
      {dir === "next" && <ChevronRight size={18} aria-hidden />}
    </a>
  );
  return (
    <nav className="pager" aria-label="Page précédente ou suivante">
      {prev ? link(prev, "prev") : <span />}
      {next ? link(next, "next") : <span />}
    </nav>
  );
}
