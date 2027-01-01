// Courbes ROC des 6 modèles.
//
// Lecture : chaque courbe montre, pour tous les seuils possibles, le taux de vrais
// positifs (sensibilité, axe vertical) en fonction du taux de faux positifs
// (1 − spécificité, axe horizontal). Plus la courbe colle au coin en haut à gauche,
// meilleur est le modèle. L'aire sous la courbe est le ROC-AUC.
//
// Le point sur chaque courbe est le point de fonctionnement réel : celui que donne
// le seuil du modèle (choisi sur la validation par l'indice de Youden).
//
// Les courbes sont très proches du coin : le mode « Zoom » agrandit la zone
// FPR 0–0,2 × TPR 0,8–1 pour voir les différences.
import { useState } from "react";
import type { ModelCard } from "../api/client";
import { fmt, pct } from "../lib/format";
import { useChart } from "../hooks/useChart";
import { modelColor } from "../lib/models";
import { linear, ticks, tprAt } from "../lib/scale";
import type { Partition } from "./CriteriaStrips";
import { Segmented, Tooltip, TooltipRow } from "./ui";

type Zoom = "full" | "zoom";

const MAX_W = 560;
const M = { left: 52, right: 16, top: 12, bottom: 44 };

const VIEWS: Record<Zoom, { x: [number, number]; y: [number, number]; step: number }> = {
  full: { x: [0, 1], y: [0, 1], step: 0.2 },
  zoom: { x: [0, 0.2], y: [0.8, 1], step: 0.05 },
};

export function RocChart(props: { cards: ModelCard[]; partition: Partition; championId: string }) {
  const [zoom, setZoom] = useState<Zoom>("zoom");
  const [focus, setFocus] = useState<string | null>(null); // modèle mis en avant (légende)
  const [cursor, setCursor] = useState<{ fpr: number; px: number; py: number } | null>(null);
  const { ref, W } = useChart(MAX_W);
  const H = Math.round(Math.max(320, W * 0.785));

  const view = VIEWS[zoom];
  const x = linear(view.x, [M.left, W - M.right]);
  const y = linear(view.y, [H - M.bottom, M.top]);

  const curves = props.cards.map((c) => {
    const ev = c.evaluation[props.partition];
    const m = ev.metrics;
    return {
      id: c.model_id,
      name: c.display_name,
      roc: ev.roc_curve,
      auc: m.roc_auc,
      // Point de fonctionnement au seuil du modèle.
      op: { fpr: m.fp / (m.fp + m.tn), tpr: m.sensitivity },
    };
  });

  const path = (fpr: number[], tpr: number[]) =>
    fpr.map((f, i) => `${i ? "L" : "M"}${x(f).toFixed(1)},${y(tpr[i]).toFixed(1)}`).join("");

  function onMove(e: React.MouseEvent) {
    const box = ref.current!.getBoundingClientRect();
    const sx = ((e.clientX - box.left) / box.width) * W; // position dans le repère du SVG
    const fpr = x.invert(sx);
    if (fpr < view.x[0] || fpr > view.x[1]) return setCursor(null);
    setCursor({ fpr, px: e.clientX - box.left, py: e.clientY - box.top });
  }

  const clipId = `roc-clip-${props.partition}`;

  return (
    <div style={{ display: "grid", gap: 10 }}>
      <div className="controls">
        <Segmented
          label="Échelle"
          value={zoom}
          onChange={setZoom}
          options={[
            { value: "zoom", label: "Zoom sur le coin" },
            { value: "full", label: "Courbe entière" },
          ]}
        />
      </div>

      {/* Légende : survoler un modèle le met en avant */}
      <div className="legend">
        {curves.map((c) => (
          <span
            key={c.id}
            className={`legend-item ${focus && focus !== c.id ? "dim" : ""}`}
            onMouseEnter={() => setFocus(c.id)}
            onMouseLeave={() => setFocus(null)}
          >
            <i className="swatch-line" style={{ background: modelColor(c.id) }} />
            {c.name}
            {c.id === props.championId ? " ★" : ""} · AUC {fmt(c.auc)}
          </span>
        ))}
      </div>

      <div className="chart" ref={ref} onMouseMove={onMove} onMouseLeave={() => setCursor(null)}>
        <svg viewBox={`0 0 ${W} ${H}`} role="img" aria-label="Courbes ROC des modèles">
          <defs>
            <clipPath id={clipId}>
              <rect x={M.left} y={M.top} width={W - M.left - M.right} height={H - M.top - M.bottom} />
            </clipPath>
          </defs>

          {/* Grille et axes */}
          {ticks(view.x[0], view.x[1], view.step).map((t) => (
            <g key={`x${t}`}>
              <line className="gridline" x1={x(t)} x2={x(t)} y1={M.top} y2={H - M.bottom} />
              <text x={x(t)} y={H - M.bottom + 16} textAnchor="middle">{fmt(t, 2)}</text>
            </g>
          ))}
          {ticks(view.y[0], view.y[1], view.step).map((t) => (
            <g key={`y${t}`}>
              <line className="gridline" x1={M.left} x2={W - M.right} y1={y(t)} y2={y(t)} />
              <text x={M.left - 8} y={y(t) + 4} textAnchor="end">{fmt(t, 2)}</text>
            </g>
          ))}
          <line className="axisline" x1={M.left} x2={W - M.right} y1={H - M.bottom} y2={H - M.bottom} />
          <text x={(M.left + W - M.right) / 2} y={H - 6} textAnchor="middle">
            Taux de faux positifs (1 − spécificité)
          </text>
          <text
            transform={`translate(12 ${(M.top + H - M.bottom) / 2}) rotate(-90)`}
            textAnchor="middle"
          >
            Taux de vrais positifs (sensibilité)
          </text>

          <g clipPath={`url(#${clipId})`}>
            {/* Diagonale = modèle qui répond au hasard (AUC 0,5) */}
            <line
              x1={x(0)} y1={y(0)} x2={x(1)} y2={y(1)}
              stroke="var(--axis)" strokeDasharray="4 4"
            />
            {curves.map((c) => (
              <path
                key={`${c.id}-${zoom}`}
                className="draw"
                pathLength={1}
                d={path(c.roc.fpr, c.roc.tpr)}
                fill="none"
                stroke={modelColor(c.id)}
                strokeWidth={focus === c.id ? 3 : 2}
                strokeLinejoin="round"
                opacity={focus && focus !== c.id ? 0.15 : 1}
              />
            ))}
            {curves.map((c) => (
              <circle
                key={`op-${c.id}`}
                cx={x(c.op.fpr)}
                cy={y(c.op.tpr)}
                r={5}
                fill={modelColor(c.id)}
                stroke="var(--surface)"
                strokeWidth={2}
                opacity={focus && focus !== c.id ? 0.15 : 1}
              />
            ))}
            {cursor && (
              <line
                x1={x(cursor.fpr)} x2={x(cursor.fpr)} y1={M.top} y2={H - M.bottom}
                stroke="var(--text-secondary)" strokeWidth={1}
              />
            )}
          </g>
        </svg>

        {cursor && (
          <Tooltip x={cursor.px} y={cursor.py} width={ref.current?.clientWidth ?? W}>
            <div className="t-title">Avec {pct(cursor.fpr)} de faux positifs</div>
            <div className="muted" style={{ marginBottom: 4 }}>sensibilité atteinte :</div>
            {curves
              .map((c) => ({ ...c, tpr: tprAt(c.roc.fpr, c.roc.tpr, cursor.fpr) }))
              .sort((a, b) => b.tpr - a.tpr)
              .map((c) => (
                <TooltipRow key={c.id} label={c.name} value={fmt(c.tpr)} color={modelColor(c.id)} />
              ))}
          </Tooltip>
        )}
      </div>
      <p className="muted small">
        Point plein : le point de fonctionnement du modèle à son seuil. Ligne pointillée : un
        modèle qui répondrait au hasard (ROC-AUC 0,5).
      </p>
    </div>
  );
}
