// Ce qui pèse dans la décision : importance native des features.
//
// Seuls trois modèles en ont une (voir docs/comprendre/phase2/08_explicabilite.md) :
//   - Forêt aléatoire et Arbre de décision : baisse d'impureté de Gini (somme = 1) ;
//   - Régression logistique : coefficient sur features standardisées, avec un signe
//     (+ pousse vers « parasitée », − vers « saine »).
// Gradient Boosting (HistGradientBoosting), KNN et SVM n'en ont pas : l'API renvoie null.
//
// Pour la régression logistique, les barres partent de 0 vers la droite (carmin, +)
// ou vers la gauche (ardoise, −). Le signe est aussi écrit, la couleur n'est pas seule.
import { useState } from "react";
import type { ModelCard } from "../api/client";
import { fmt } from "../lib/format";
import { useChart } from "../hooks/useChart";
import { linear } from "../lib/scale";
import { Tooltip, TooltipRow } from "./ui";

const TOP_N = 15;
const MAX_W = 620;
const BAR_H = 14;

export function Importances({ cards }: { cards: ModelCard[] }) {
  const withImp = cards.filter((c) => c.importances.native);
  const without = cards.filter((c) => !c.importances.native);
  const [selected, setSelected] = useState(withImp[0]?.model_id ?? "");
  const { ref, W } = useChart(MAX_W);
  const narrow = W < 480; // le nom passe au-dessus de sa barre
  const rowH = narrow ? 36 : 22;
  const [hover, setHover] = useState<{ i: number; x: number; y: number } | null>(null);

  const card = withImp.find((c) => c.model_id === selected) ?? withImp[0];
  if (!card) return <p className="muted">Aucun modèle n'a d'importance native.</p>;
  const block = card.importances.native!;
  const signed = block.values.some((v) => v.signed_value != null);

  // Les TOP_N features les plus importantes (en valeur absolue).
  const rows = [...block.values].sort((a, b) => b.importance - a.importance).slice(0, TOP_N);
  const values = rows.map((r) => (signed ? (r.signed_value ?? 0) : r.importance));
  const maxAbs = Math.max(...values.map(Math.abs));

  // Signé : axe symétrique autour de 0. Sinon : de 0 au maximum.
  const domain: [number, number] = signed ? [-maxAbs, maxAbs] : [0, maxAbs];
  const x = linear(domain, narrow ? [signed ? 44 : 0, W - 48] : [170, W - 56]);
  const H = rows.length * rowH + 8;

  return (
    <div style={{ display: "grid", gap: 10 }}>
      <div className="controls">
        <label className="small muted" htmlFor="imp-model">Modèle</label>
        <select id="imp-model" value={card.model_id} onChange={(e) => setSelected(e.target.value)}>
          {withImp.map((c) => (
            <option key={c.model_id} value={c.model_id}>{c.display_name}</option>
          ))}
        </select>
      </div>
      <p className="muted small">
        {block.description} Les {TOP_N} features les plus importantes sur {block.values.length}.
      </p>
      {signed && (
        <div className="legend">
          <span className="legend-item"><i className="swatch" style={{ background: "var(--div-pos)" }} />+ pousse vers « parasitée »</span>
          <span className="legend-item"><i className="swatch" style={{ background: "var(--div-neg)" }} />− pousse vers « saine »</span>
        </div>
      )}
      <div className="chart" ref={ref} onMouseLeave={() => setHover(null)}>
        <svg viewBox={`0 0 ${W} ${H}`} role="img" aria-label={`Importance des features, ${card.display_name}`}>
          <line className="axisline" x1={x(0)} x2={x(0)} y1={0} y2={H} />
          {rows.map((r, i) => {
            const v = values[i];
            const cy = 4 + i * rowH + (narrow ? 25 : rowH / 2);
            const nameY = narrow ? cy - 12 : cy + 4;
            const x0 = Math.min(x(0), x(v));
            const w = Math.max(Math.abs(x(v) - x(0)), 1);
            const color = !signed || v >= 0 ? "var(--div-pos)" : "var(--div-neg)";
            return (
              <g
                key={r.feature}
                opacity={!hover || hover.i === i ? 1 : 0.4}
                onMouseMove={(e) => {
                  const box = ref.current!.getBoundingClientRect();
                  setHover({ i, x: e.clientX - box.left, y: e.clientY - box.top });
                }}
              >
                <rect x={0} y={4 + i * rowH} width={W} height={rowH} fill="transparent" />
                <text x={0} y={nameY} className="label-strong" style={{ fontFamily: "ui-monospace, monospace", fontSize: 11 }}>
                  {r.feature}
                </text>
                <rect x={x0} y={cy - BAR_H / 2} width={w} height={BAR_H} rx={3} fill={color} className={v >= 0 ? "grow-x" : "grow-x from-right"} />
                <text
                  x={v >= 0 ? x(v) + 6 : x(v) - 6}
                  y={cy + 4}
                  textAnchor={v >= 0 ? "start" : "end"}
                >
                  {signed && v > 0 ? "+" : ""}
                  {fmt(v, signed ? 2 : 3)}
                </text>
              </g>
            );
          })}
        </svg>
        {hover && (
          <Tooltip x={hover.x} y={hover.y} width={ref.current?.clientWidth ?? W}>
            <div className="t-title">{rows[hover.i].feature}</div>
            <TooltipRow label={signed ? "Coefficient" : "Importance"} value={fmt(values[hover.i], 4)} />
            <TooltipRow label="Rang" value={`${hover.i + 1} / ${block.values.length}`} />
          </Tooltip>
        )}
      </div>
      {without.length > 0 && (
        <p className="muted small">
          Sans importance native : {without.map((c) => c.display_name).join(", ")}.
        </p>
      )}
    </div>
  );
}
