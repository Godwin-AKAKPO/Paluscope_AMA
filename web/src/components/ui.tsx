// Composants d'interface réutilisés partout : carte, sélecteur segmenté,
// info-bulle, légende, état de chargement, statut.
import type { ReactNode } from "react";
import { ApiError } from "../api/client";

/** Une carte : titre, sous-titre, contrôles à droite, puis le contenu. */
export function Card(props: {
  title: string;
  subtitle?: ReactNode;
  actions?: ReactNode;
  children: ReactNode;
}) {
  return (
    <section className="card">
      <div className="card-head">
        <div>
          <h2>{props.title}</h2>
          {props.subtitle && <p className="muted small">{props.subtitle}</p>}
        </div>
        {props.actions && <div className="controls">{props.actions}</div>}
      </div>
      {props.children}
    </section>
  );
}

/** Sélecteur à quelques options (ex. Test / Validation). */
export function Segmented<T extends string>(props: {
  value: T;
  options: { value: T; label: string }[];
  onChange: (v: T) => void;
  label: string;
}) {
  return (
    <div className="seg" role="group" aria-label={props.label}>
      {props.options.map((o) => (
        <button
          key={o.value}
          aria-pressed={o.value === props.value}
          onClick={() => props.onChange(o.value)}
        >
          {o.label}
        </button>
      ))}
    </div>
  );
}

/** Info-bulle positionnée dans un conteneur `.chart` (position: relative). */
export function Tooltip(props: { x: number; y: number; width: number; children: ReactNode }) {
  // On place la bulle à droite du curseur, ou à gauche si elle déborderait.
  const left = props.x + 260 > props.width ? Math.max(0, props.x - 270) : props.x + 14;
  return (
    <div className="tooltip" style={{ left, top: Math.max(0, props.y - 10) }}>
      {props.children}
    </div>
  );
}

export function TooltipRow(props: { label: ReactNode; value: ReactNode; color?: string }) {
  return (
    <div className="t-row">
      <span>
        {props.color && <i className="swatch" style={{ background: props.color }} />}
        {props.label}
      </span>
      <span>{props.value}</span>
    </div>
  );
}

/** Pendant le chargement, ou en cas d'erreur de l'API. */
export function Loading({ error, isLoading }: { error: unknown; isLoading: boolean }) {
  if (error) {
    const msg = error instanceof ApiError ? `${error.code} : ${error.message}` : String(error);
    return <div className="error-box">{msg}</div>;
  }
  if (isLoading) return <p className="muted">Chargement…</p>;
  return null;
}

/** Statut avec icône + texte : la couleur n'est jamais seule à porter le sens. */
export function Status(props: { kind: "good" | "warning" | "critical"; children: ReactNode }) {
  const icon = { good: "✓", warning: "!", critical: "●" }[props.kind];
  return (
    <span className={`status ${props.kind}`}>
      <span className="status-icon" aria-hidden>
        {icon}
      </span>
      {props.children}
    </span>
  );
}

/** Court commentaire sous un graphique : ce qu'il faut en retenir. */
export function Comment({ children, label = "À retenir" }: { children: ReactNode; label?: string }) {
  return (
    <div className="chart-comment">
      <b>{label} :</b> {children}
    </div>
  );
}
