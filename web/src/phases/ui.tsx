// Petits composants d'interface des pages Phase 0 et Phase 1 : en-tête de page,
// cartes d'indicateur, panneaux de texte, encadrés d'alerte.
import type { ReactNode } from "react";
import { CountUp } from "../components/CountUp";

/** En-tête de page : surtitre (phase, étape), titre, sous-titre. */
export function PhaseIntro(props: { eyebrow: string; title: string; subtitle?: ReactNode }) {
  return (
    <div className="page-intro" data-eyebrow={props.eyebrow}>
      <h1>{props.title}</h1>
      {props.subtitle && <p className="muted">{props.subtitle}</p>}
    </div>
  );
}

type Tone = "clean" | "raw" | "rej";

/** Carte d'indicateur : libellé, grande valeur, badge. */
export function Kpi(props: { label: string; value: ReactNode; badge: ReactNode; tone?: Tone }) {
  return (
    <div className="kpi">
      <span className="kpi-label">{props.label}</span>
      <span className="kpi-value"><CountUp value={props.value} /></span>
      <span className={`badge badge-${props.tone ?? "clean"}`}>{props.badge}</span>
    </div>
  );
}

export function KpiRow({ children }: { children: ReactNode }) {
  return <div className="kpi-row">{children}</div>;
}

/** Panneau de texte encadré (paragraphes). */
export function InfoPanel({ children }: { children: ReactNode }) {
  return <div className="info-panel">{children}</div>;
}

/** Encadré coloré : information, attention ou succès (icône + texte). */
export function Callout(props: { tone: "info" | "warning" | "success" | "error"; children: ReactNode }) {
  const icon = { info: "i", warning: "!", success: "✓", error: "×" }[props.tone];
  return (
    <div className={`callout callout-${props.tone}`} role={props.tone === "warning" || props.tone === "error" ? "alert" : undefined}>
      <span className="callout-icon" aria-hidden>{icon}</span>
      <div>{props.children}</div>
    </div>
  );
}

/** Titre de section dans une page de phase. */
export function SectionTitle(props: { children: ReactNode; sub?: ReactNode }) {
  return (
    <div className="phase-section-title">
      <h2>{props.children}</h2>
      {props.sub && <p className="muted small">{props.sub}</p>}
    </div>
  );
}

/** Carte « problème / solution » de l'étape Nettoyage. */
export function ProblemCard(props: { title: string; meta: string; constat: ReactNode; risque: ReactNode; solution: ReactNode }) {
  return (
    <div className="problem-card">
      <h3>{props.title}</h3>
      <p className="problem-meta">{props.meta}</p>
      <p><b>Constat :</b> {props.constat}</p>
      <p><b>Risque évité :</b> {props.risque}</p>
      <div className="solution-box"><b>Solution appliquée :</b> {props.solution}</div>
    </div>
  );
}

/** Note « légende et solution » sous un graphique. */
export function ChartNote({ children }: { children: ReactNode }) {
  return <div className="chart-note"><b>Légende et solution :</b> {children}</div>;
}

/** Image avec titre et légende (étapes de traitement). */
export function Figure(props: { src: string; title?: ReactNode; caption?: ReactNode; alt?: string; pixelated?: boolean; maxWidth?: number }) {
  return (
    <figure className="step-figure" style={props.maxWidth ? { maxWidth: props.maxWidth } : undefined}>
      {props.title && <figcaption className="step-title">{props.title}</figcaption>}
      <img src={props.src} alt={props.alt ?? ""} className={props.pixelated ? "pixelated" : undefined} />
      {props.caption && <p className="muted small">{props.caption}</p>}
    </figure>
  );
}
