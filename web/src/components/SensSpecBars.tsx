// « Ce qui distingue vraiment les modèles » (rapport, section 10.4) :
// sensibilité et spécificité de chaque modèle, côte à côte, au seuil de Youden.
//
// L'axe commence à 0,88 (comme dans le rapport) : toutes les valeurs sont entre 0,91
// et 0,97, des barres partant de 0 auraient toutes la même hauteur.
// Les deux séries sont distinguées par la couleur ET par la légende ; la valeur est
// écrite au-dessus de chaque barre.
import { useRef, useState } from "react";
import type { ModelCard } from "../api/client";
import { fmt, int } from "../lib/format";
import { algoKey, ORDER } from "../lib/models";
import { linear, ticks } from "../lib/scale";
import type { Partition } from "./CriteriaStrips";
import { Tooltip, TooltipRow } from "./ui";

const W = 1000;
const H = 330;
const LEFT = 44;
const TOP = 26;
const BOTTOM = 52;
const DOMAIN: [number, number] = [0.88, 1.0];
const SENS = "var(--accent)";
const SPEC = "var(--div-neg, #4a6b8a)";

export function SensSpecBars(props: { cards: ModelCard[]; partition: Partition; championId: string }) {
  const ref = useRef<HTMLDivElement>(null);
  const [hover, setHover] = useState<{ i: number; x: number; y: number } | null>(null);

  const rows = [...props.cards].sort((a, b) => {
    const ia = ORDER.indexOf(algoKey(a.model_id));
    const ib = ORDER.indexOf(algoKey(b.model_id));
    return (ia < 0 ? 99 : ia) - (ib < 0 ? 99 : ib);
  });
  const y = linear(DOMAIN, [H - BOTTOM, TOP]);
  const band = (W - LEFT) / rows.length;
  const barW = Math.min(46, band * 0.3);

  return (
    <div style={{ display: "grid", gap: 10 }}>
      <div className="legend">
        <span className="legend-item"><i className="swatch" style={{ background: SENS }} />Sensibilité (parasites détectés)</span>
        <span className="legend-item"><i className="swatch" style={{ background: SPEC }} />Spécificité (cellules saines reconnues)</span>
      </div>
      <div className="chart" ref={ref} onMouseLeave={() => setHover(null)}>
        <svg viewBox={`0 0 ${W} ${H}`} role="img" aria-label="Sensibilité et spécificité par modèle">
          {ticks(DOMAIN[0], DOMAIN[1], 0.02).map((t) => (
            <g key={t}>
              <line className="gridline" x1={LEFT} x2={W} y1={y(t)} y2={y(t)} />
              <text x={LEFT - 8} y={y(t) + 4} textAnchor="end">{fmt(t, 2)}</text>
            </g>
          ))}
          {rows.map((c, i) => {
            const m = c.evaluation[props.partition].metrics;
            const cx = LEFT + band * i + band / 2;
            const champ = c.model_id === props.championId;
            const bars = [
              { v: m.sensitivity, color: SENS, x: cx - barW - 2 },
              { v: m.specificity, color: SPEC, x: cx + 2 },
            ];
            return (
              <g
                key={c.model_id}
                opacity={!hover || hover.i === i ? 1 : 0.4}
                onMouseMove={(e) => {
                  const box = ref.current!.getBoundingClientRect();
                  setHover({ i, x: e.clientX - box.left, y: e.clientY - box.top });
                }}
              >
                <rect x={LEFT + band * i} y={TOP - 20} width={band} height={H - TOP} fill="transparent" />
                {bars.map((b) => (
                  <g key={b.color}>
                    <rect x={b.x} y={y(b.v)} width={barW} height={y(DOMAIN[0]) - y(b.v)} rx={3} fill={b.color} />
                    <text x={b.x + barW / 2} y={y(b.v) - 6} textAnchor="middle" className="label-strong">{fmt(b.v)}</text>
                  </g>
                ))}
                <text x={cx} y={H - BOTTOM + 20} textAnchor="middle" className="label-strong">
                  {c.display_name}{champ ? " ★" : ""}
                </text>
                <text x={cx} y={H - BOTTOM + 36} textAnchor="middle">{int(m.fn)} parasites manqués</text>
              </g>
            );
          })}
        </svg>
        {hover && (() => {
          const c = rows[hover.i];
          const m = c.evaluation[props.partition].metrics;
          return (
            <Tooltip x={hover.x} y={hover.y} width={ref.current?.clientWidth ?? W}>
              <div className="t-title">{c.display_name}</div>
              <TooltipRow label="Sensibilité" value={`${fmt(m.sensitivity)} = ${int(m.tp)} / ${int(m.tp + m.fn)}`} color={SENS} />
              <TooltipRow label="Spécificité" value={`${fmt(m.specificity)} = ${int(m.tn)} / ${int(m.tn + m.fp)}`} color={SPEC} />
              <TooltipRow label="Parasites manqués (FN)" value={int(m.fn)} />
              <TooltipRow label="Fausses alertes (FP)" value={int(m.fp)} />
              <TooltipRow label="Seuil" value={fmt(c.threshold.value)} />
            </Tooltip>
          );
        })()}
      </div>
    </div>
  );
}
