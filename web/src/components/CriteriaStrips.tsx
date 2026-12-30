// Comparaison des 6 modèles sur chaque critère du cahier des charges.
//
// Forme choisie : un petit graphique par critère (« petits multiples »), avec une
// ligne par modèle et un point à sa valeur. Pourquoi pas des barres ? Toutes les
// valeurs sont entre 0,91 et 0,99 : des barres partant de 0 seraient toutes
// identiques. Un point sur un axe qui commence à 0,90 montre les écarts, et l'axe
// est annoncé clairement.
//
// Au survol d'une ligne, l'info-bulle redonne le calcul avec les vrais comptages
// (ex. sensibilité = VP / (VP + FN) = 1 218 / 1 287).
import { useState } from "react";
import type { Metrics, ModelCard } from "../api/client";
import { CRITERIA, type CriterionKey } from "../lib/criteria";
import { fmt, int } from "../lib/format";
import { useChart } from "../hooks/useChart";
import { modelColor } from "../lib/models";
import { linear, ticks } from "../lib/scale";
import { Tooltip, TooltipRow } from "./ui";

export type Partition = "test" | "val";

const DOMAIN: [number, number] = [0.9, 1.0];
const MAX_W = 380; // le graphique suit la largeur de sa carte, sans dépasser cette valeur
const LABEL_W = 150; // colonne des noms de modèles
const VALUE_W = 48; // colonne des valeurs
const ROW_H = 26;
const TOP = 6;
const AXIS_H = 22;

/** Le détail du calcul d'un critère, avec les comptages réels. */
function formula(key: CriterionKey, m: Metrics): string | null {
  switch (key) {
    case "sensitivity":
      return `VP / (VP + FN) = ${int(m.tp)} / ${int(m.tp + m.fn)}`;
    case "specificity":
      return `VN / (VN + FP) = ${int(m.tn)} / ${int(m.tn + m.fp)}`;
    case "precision":
      return `VP / (VP + FP) = ${int(m.tp)} / ${int(m.tp + m.fp)}`;
    default:
      return null;
  }
}

function Strip(props: {
  criterion: (typeof CRITERIA)[number];
  cards: ModelCard[];
  partition: Partition;
  championId: string;
}) {
  const { criterion, cards, partition } = props;
  const { ref, W } = useChart(MAX_W);
  const [hover, setHover] = useState<{ id: string; x: number; y: number } | null>(null);

  // Tri du meilleur au moins bon sur ce critère. La couleur, elle, suit le modèle.
  const rows = cards
    .map((c) => ({ card: c, m: c.evaluation[partition].metrics }))
    .sort((a, b) => b.m[criterion.key] - a.m[criterion.key]);

  const x = linear(DOMAIN, [LABEL_W, W - VALUE_W - 8]);
  const H = TOP + rows.length * ROW_H + AXIS_H;
  const hovered = rows.find((r) => r.card.model_id === hover?.id);

  return (
    <div className="criterion">
      <h3>{criterion.label}</h3>
      <div
        className="chart"
        ref={ref}
        onMouseLeave={() => setHover(null)}
      >
        <svg viewBox={`0 0 ${W} ${H}`} role="img" aria-label={`${criterion.label} par modèle`}>
          {/* Graduations verticales */}
          {ticks(DOMAIN[0], DOMAIN[1], W < 360 ? 0.05 : 0.02).map((t) => (
            <g key={t}>
              <line className="gridline" x1={x(t)} x2={x(t)} y1={TOP} y2={H - AXIS_H} />
              <text x={x(t)} y={H - 6} textAnchor="middle">
                {fmt(t, 2)}
              </text>
            </g>
          ))}
          {rows.map((r, i) => {
            const y = TOP + i * ROW_H + ROW_H / 2;
            const v = r.m[criterion.key];
            const isChamp = r.card.model_id === props.championId;
            const active = !hover || hover.id === r.card.model_id;
            return (
              <g
                key={r.card.model_id}
                opacity={active ? 1 : 0.35}
                onMouseMove={(e) => {
                  const box = ref.current!.getBoundingClientRect();
                  setHover({ id: r.card.model_id, x: e.clientX - box.left, y: e.clientY - box.top });
                }}
              >
                {/* Zone de survol plus grande que le point */}
                <rect x={0} y={y - ROW_H / 2} width={W} height={ROW_H} fill="transparent" />
                <text x={0} y={y + 4} className="label-strong">
                  {r.card.display_name}
                  {isChamp ? " ★" : ""}
                </text>
                <line className="axisline" x1={LABEL_W} x2={x(v)} y1={y} y2={y} strokeDasharray="2 3" />
                <circle
                  cx={x(Math.max(v, DOMAIN[0]))}
                  cy={y}
                  r={6}
                  fill={modelColor(r.card.model_id)}
                  stroke="var(--surface)"
                  strokeWidth={2}
                />
                <text x={W} y={y + 4} textAnchor="end" className="label-strong">
                  {fmt(v)}
                </text>
              </g>
            );
          })}
        </svg>
        {hover && hovered && (
          <Tooltip x={hover.x} y={hover.y} width={ref.current?.clientWidth ?? W}>
            <div className="t-title">{hovered.card.display_name}</div>
            <TooltipRow
              label={criterion.label}
              value={fmt(hovered.m[criterion.key], 4)}
              color={modelColor(hovered.card.model_id)}
            />
            {formula(criterion.key, hovered.m) && (
              <div className="muted">{formula(criterion.key, hovered.m)}</div>
            )}
          </Tooltip>
        )}
      </div>
      <p className="def">{criterion.definition}</p>
    </div>
  );
}

export function CriteriaStrips(props: {
  cards: ModelCard[];
  partition: Partition;
  championId: string;
}) {
  return (
    <div className="grid-3">
      {CRITERIA.map((c) => (
        <Strip key={c.key} criterion={c} {...props} />
      ))}
    </div>
  );
}
