// ROC-AUC de chaque modèle à trois moments : validation croisée (sur le train),
// validation, test.
//
// Pourquoi ce graphique ? Si les trois valeurs sont proches, le modèle ne s'est pas
// sur-adapté au train et il n'y a pas de fuite de données. Le trait horizontal
// autour du point CV montre la variation entre les 5 plis (moyenne ± écart-type) :
// les écarts entre modèles plus petits que ce trait ne sont pas significatifs.
//
// Les trois moments sont distingués par la forme du point, pas par la couleur
// (la couleur est réservée à l'identité des modèles dans les autres graphiques).
import { useState } from "react";
import type { ModelCard } from "../api/client";
import { fmt } from "../lib/format";
import { useChart } from "../hooks/useChart";
import { linear, ticks } from "../lib/scale";
import { Tooltip, TooltipRow } from "./ui";

const MAX_W = 1000;
const ROW_H = 30;
const TOP = 8;
const AXIS_H = 24;
const DOMAIN: [number, number] = [0.97, 1.0];

function Marker({ kind, cx, cy }: { kind: "cv" | "val" | "test"; cx: number; cy: number }) {
  if (kind === "cv")
    return <circle cx={cx} cy={cy} r={5} fill="var(--surface)" stroke="var(--text-primary)" strokeWidth={2} />;
  if (kind === "val")
    return <rect x={cx - 5} y={cy - 5} width={10} height={10} rx={1.5} fill="var(--text-secondary)" stroke="var(--surface)" strokeWidth={1.5} />;
  // Test : un losange plein, pour ne pas le confondre avec le cercle de la CV.
  return (
    <path
      d={`M${cx},${cy - 7}L${cx + 7},${cy}L${cx},${cy + 7}L${cx - 7},${cy}Z`}
      fill="var(--text-primary)" stroke="var(--surface)" strokeWidth={1.5}
    />
  );
}

export function AucConsistency({ cards, championId }: { cards: ModelCard[]; championId: string }) {
  const { ref, W } = useChart(MAX_W);
  const labelW = W < 640 ? 138 : 160;
  const [hover, setHover] = useState<{ i: number; x: number; y: number } | null>(null);
  const x = linear(DOMAIN, [labelW, W - 16]);
  const H = TOP + cards.length * ROW_H + AXIS_H;

  const rows = cards.map((c) => ({
    card: c,
    cv: c.cross_validation.best_score_mean,
    cvStd: c.cross_validation.best_score_std,
    val: c.evaluation.val.metrics.roc_auc,
    test: c.evaluation.test.metrics.roc_auc,
  }));
  const clamp = (v: number) => Math.min(Math.max(v, DOMAIN[0]), DOMAIN[1]);

  return (
    <div style={{ display: "grid", gap: 10 }}>
      <div className="legend">
        <span className="legend-item">
          <svg width="14" height="14"><Marker kind="cv" cx={7} cy={7} /></svg>
          Validation croisée (moyenne ± écart-type des 5 plis)
        </span>
        <span className="legend-item">
          <svg width="14" height="14"><Marker kind="val" cx={7} cy={7} /></svg>Validation
        </span>
        <span className="legend-item">
          <svg width="14" height="14"><Marker kind="test" cx={7} cy={7} /></svg>Test
        </span>
      </div>
      <div className="chart" ref={ref} onMouseLeave={() => setHover(null)}>
        <svg viewBox={`0 0 ${W} ${H}`} role="img" aria-label="ROC-AUC en validation croisée, validation et test">
          {ticks(DOMAIN[0], DOMAIN[1], W < 640 ? 0.01 : 0.005).map((t) => (
            <g key={t}>
              <line className="gridline" x1={x(t)} x2={x(t)} y1={TOP} y2={H - AXIS_H} />
              <text x={x(t)} y={H - 6} textAnchor="middle">{fmt(t, 3)}</text>
            </g>
          ))}
          {rows.map((r, i) => {
            const cy = TOP + i * ROW_H + ROW_H / 2;
            return (
              <g
                key={r.card.model_id}
                opacity={!hover || hover.i === i ? 1 : 0.35}
                onMouseMove={(e) => {
                  const box = ref.current!.getBoundingClientRect();
                  setHover({ i, x: e.clientX - box.left, y: e.clientY - box.top });
                }}
              >
                <rect x={0} y={cy - ROW_H / 2} width={W} height={ROW_H} fill="transparent" />
                <text x={0} y={cy + 4} className="label-strong">
                  {r.card.display_name}{r.card.model_id === championId ? " ★" : ""}
                </text>
                <line
                  x1={x(clamp(r.cv - r.cvStd))} x2={x(clamp(r.cv + r.cvStd))} y1={cy} y2={cy}
                  stroke="var(--text-secondary)" strokeWidth={2} strokeLinecap="round"
                />
                <Marker kind="cv" cx={x(clamp(r.cv))} cy={cy} />
                <Marker kind="val" cx={x(clamp(r.val))} cy={cy} />
                <Marker kind="test" cx={x(clamp(r.test))} cy={cy} />
              </g>
            );
          })}
        </svg>
        {hover && (
          <Tooltip x={hover.x} y={hover.y} width={ref.current?.clientWidth ?? W}>
            <div className="t-title">{rows[hover.i].card.display_name}</div>
            <TooltipRow label="CV (train)" value={`${fmt(rows[hover.i].cv, 4)} ± ${fmt(rows[hover.i].cvStd, 4)}`} />
            <TooltipRow label="Validation" value={fmt(rows[hover.i].val, 4)} />
            <TooltipRow label="Test" value={fmt(rows[hover.i].test, 4)} />
          </Tooltip>
        )}
      </div>
    </div>
  );
}
