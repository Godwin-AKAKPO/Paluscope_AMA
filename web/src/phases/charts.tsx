// Graphiques SVG des pages Phase 0 et Phase 1 (ils remplacent Plotly et Matplotlib
// des apps Streamlit, sans bibliothèque). Chaque graphique est
// redessiné à la largeur de sa carte (useChart) : le texte reste lisible sur téléphone. Survoler un élément affiche sa valeur (<title>).
import type { ReactNode } from "react";
import { int } from "../lib/format";
import { useChart } from "../hooks/useChart";
import { linear } from "../lib/scale";

const nfDec = (d: number) => new Intl.NumberFormat("fr-FR", { maximumFractionDigits: d });

/** Graduations « rondes » (1, 2, 2,5, 5 × 10^n) couvrant [a, b]. */
export function niceTicks(a: number, b: number, count = 5): number[] {
  if (a === b) return [a];
  const raw = (b - a) / count;
  const mag = 10 ** Math.floor(Math.log10(raw));
  const step = [1, 2, 2.5, 5, 10].map((m) => m * mag).find((s) => s >= raw) ?? raw;
  const out: number[] = [];
  for (let v = Math.ceil(a / step) * step; v <= b + step * 1e-9; v += step) out.push(+v.toPrecision(12));
  return out;
}

const tickLabel = (v: number) => (Math.abs(v) >= 1000 ? int(v) : nfDec(4).format(v));

type Frame = { W: number; H: number; M: { l: number; r: number; t: number; b: number } };

/** Axes, grille et titres d'axes communs. */
function Axes(props: {
  f: Frame;
  x: ReturnType<typeof linear>;
  y: ReturnType<typeof linear>;
  xTicks?: number[];
  yTicks: number[];
  xLabel?: string;
  yLabel?: string;
}) {
  const { f, x, y } = props;
  return (
    <g>
      {props.yTicks.map((t) => (
        <g key={`y${t}`}>
          <line className="gridline" x1={f.M.l} x2={f.W - f.M.r} y1={y(t)} y2={y(t)} />
          <text x={f.M.l - 8} y={y(t) + 4} textAnchor="end">{tickLabel(t)}</text>
        </g>
      ))}
      {props.xTicks?.map((t) => (
        <text key={`x${t}`} x={x(t)} y={f.H - f.M.b + 18} textAnchor="middle">{tickLabel(t)}</text>
      ))}
      <line className="axisline" x1={f.M.l} x2={f.W - f.M.r} y1={f.H - f.M.b} y2={f.H - f.M.b} />
      {props.xLabel && (
        <text x={(f.M.l + f.W - f.M.r) / 2} y={f.H - 6} textAnchor="middle">{props.xLabel}</text>
      )}
      {props.yLabel && (
        <text transform={`translate(14 ${(f.M.t + f.H - f.M.b) / 2}) rotate(-90)`} textAnchor="middle">
          {props.yLabel}
        </text>
      )}
    </g>
  );
}

export function Legend(props: { items: { label: ReactNode; color: string }[] }) {
  return (
    <div className="legend">
      {props.items.map((it, i) => (
        <span key={i} className="legend-item">
          <i className="swatch" style={{ background: it.color }} />
          {it.label}
        </span>
      ))}
    </div>
  );
}

/** Nuage de points coloré par catégorie. */
export function ScatterChart(props: {
  points: [number, number, number][];
  colors: string[];
  xLabel: string;
  yLabel: string;
  height?: number;
}) {
  const { ref, W } = useChart(640);
  const f: Frame = { W, H: props.height ?? (W < 480 ? 280 : 340), M: { l: 56, r: 14, t: 10, b: 46 } };
  const xs = props.points.map((p) => p[0]);
  const ys = props.points.map((p) => p[1]);
  const xd: [number, number] = [Math.min(...xs), Math.max(...xs)];
  const yd: [number, number] = [Math.min(...ys), Math.max(...ys)];
  const pad = (d: [number, number]): [number, number] => [d[0] - (d[1] - d[0]) * 0.04, d[1] + (d[1] - d[0]) * 0.04];
  const x = linear(pad(xd), [f.M.l, f.W - f.M.r]);
  const y = linear(pad(yd), [f.H - f.M.b, f.M.t]);
  return (
    <div className="chart" ref={ref}>
      <svg viewBox={`0 0 ${f.W} ${f.H}`} role="img" aria-label={`${props.yLabel} selon ${props.xLabel}`}>
        <Axes f={f} x={x} y={y} xTicks={niceTicks(...pad(xd), W < 480 ? 4 : 5)} yTicks={niceTicks(...pad(yd))} xLabel={props.xLabel} yLabel={props.yLabel} />
        {props.points.map((p, i) => (
          <circle key={i} cx={x(p[0])} cy={y(p[1])} r={3} fill={props.colors[p[2]]} fillOpacity={0.6} className="pop" style={{ animationDelay: `${(i % 12) * 50}ms` }}>
            <title>{`${props.xLabel} : ${p[0]} · ${props.yLabel} : ${p[1]}`}</title>
          </circle>
        ))}
      </svg>
    </div>
  );
}

// Palette « Viridis » (celle de Plotly), 9 points d'ancrage interpolés.
const VIRIDIS = ["#440154", "#472d7b", "#3b528b", "#2c728e", "#21918c", "#28ae80", "#5ec962", "#addc30", "#fde725"];
export function viridis(t: number): string {
  const s = Math.min(1, Math.max(0, t)) * (VIRIDIS.length - 1);
  const i = Math.min(VIRIDIS.length - 2, Math.floor(s));
  const k = s - i;
  const a = VIRIDIS[i].match(/\w\w/g)!.map((h) => parseInt(h, 16));
  const b = VIRIDIS[i + 1].match(/\w\w/g)!.map((h) => parseInt(h, 16));
  return `rgb(${a.map((v, j) => Math.round(v + (b[j] - v) * k)).join(",")})`;
}

/** Nuage de points coloré par une valeur continue (échelle Viridis + barre de couleur). */
export function ScatterContinuous(props: {
  x: number[];
  y: number[];
  c: number[];
  xLabel: string;
  yLabel: string;
  cLabel: string;
}) {
  const { ref, W } = useChart(720);
  const f: Frame = { W, H: W < 480 ? 320 : 380, M: { l: W < 480 ? 54 : 64, r: W < 480 ? 62 : 96, t: 10, b: 46 } };
  const fin = (a: number[]) => a.filter((v) => v != null && Number.isFinite(v));
  const ext = (a: number[]): [number, number] => {
    const v = fin(a);
    const lo = Math.min(...v), hi = Math.max(...v);
    const p = (hi - lo || 1) * 0.04;
    return [lo - p, hi + p];
  };
  const xd = ext(props.x), yd = ext(props.y);
  const cv = fin(props.c);
  const c0 = cv.length ? Math.min(...cv) : 0;
  const c1 = cv.length ? Math.max(...cv) : 1;
  const flat = c1 === c0; // une seule valeur : une seule couleur, une seule graduation
  const tOf = (v: number) => (flat ? 1 : (v - c0) / (c1 - c0));
  const x = linear(xd, [f.M.l, f.W - f.M.r]);
  const y = linear(yd, [f.H - f.M.b, f.M.t]);
  const barX = f.W - f.M.r + (W < 480 ? 12 : 24);
  const barY = linear(flat ? [c0 - 1, c0] : [c0, c1], [f.H - f.M.b, f.M.t + 20]);
  const hasMissing = props.c.some((v) => v == null || !Number.isFinite(v));
  return (
    <div className="chart" ref={ref}>
      <svg viewBox={`0 0 ${f.W} ${f.H}`} role="img" aria-label={`${props.yLabel} selon ${props.xLabel}`}>
        <defs>
          <linearGradient id="viridis-bar" x1="0" y1="1" x2="0" y2="0">
            {VIRIDIS.map((col, i) => <stop key={col} offset={i / (VIRIDIS.length - 1)} stopColor={col} />)}
          </linearGradient>
        </defs>
        <Axes f={f} x={x} y={y} xTicks={niceTicks(...xd, W < 480 ? 3 : 5)} yTicks={niceTicks(...yd)} xLabel={props.xLabel} yLabel={props.yLabel} />
        {props.x.map((xv, i) => {
          const yv = props.y[i];
          if (xv == null || yv == null || !Number.isFinite(xv) || !Number.isFinite(yv)) return null;
          return (
            <circle key={i} cx={x(xv)} cy={y(yv)} r={3}
                    fill={props.c[i] == null || !Number.isFinite(props.c[i]) ? "#b8b2ab" : viridis(tOf(props.c[i]))} fillOpacity={0.7} className="pop" style={{ animationDelay: `${(i % 12) * 50}ms` }}>
              <title>{`${props.xLabel} : ${nfDec(4).format(xv)} · ${props.yLabel} : ${nfDec(4).format(yv)} · ${props.cLabel} : ${props.c[i] == null ? "—" : nfDec(3).format(props.c[i])}`}</title>
            </circle>
          );
        })}
        <text x={f.W} y={f.M.t + 10} textAnchor="end" className="label-strong">{props.cLabel}</text>
        <rect x={barX} y={f.M.t + 20} width={14} height={f.H - f.M.b - f.M.t - 20} fill="url(#viridis-bar)" rx={3} />
        {(flat ? [c0] : niceTicks(c0, c1, 4)).map((t) => (
          <text key={t} x={barX + 20} y={barY(t) + 4}>{nfDec(2).format(t)}</text>
        ))}
      </svg>
      {hasMissing && (
        <Legend items={[{ label: `Point gris : ${props.cLabel.toLowerCase()} non renseigné pour cette ligne`, color: "#b8b2ab" }]} />
      )}
    </div>
  );
}

/** Texte centré, coupé entre les mots pour tenir dans `width` (SVG ne le fait pas seul).
 *  `up` : les lignes s'empilent vers le haut, la dernière reste à `y`. */
function WrappedText(props: { x: number; y: number; width: number; text: string; up?: boolean; fill?: string }) {
  const room = Math.max(6, Math.floor(props.width / 6.4)); // environ 6,4 px par caractère à 12 px
  const lines: string[] = [];
  for (const word of props.text.split(" ")) {
    const last = lines[lines.length - 1];
    if (last !== undefined && `${last} ${word}`.length <= room) lines[lines.length - 1] = `${last} ${word}`;
    else lines.push(word);
  }
  const first = props.up ? props.y - (lines.length - 1) * 14 : props.y;
  return (
    <text textAnchor="middle" className="label-strong" style={props.fill ? { fill: props.fill } : undefined}>
      {lines.map((line, i) => <tspan key={i} x={props.x} y={first + i * 14}>{line}</tspan>)}
    </text>
  );
}

/** Barres verticales (avec texte au-dessus ou dans la barre). */
export function VBarChart(props: {
  items: { label: string; value: number; color: string; text?: string }[];
  yDomain?: [number, number];
  yLabel?: string;
  textInside?: boolean;
  height?: number;
  title?: string;
}) {
  const { ref, W } = useChart(480, 240);
  const f: Frame = { W, H: props.height ?? 300, M: { l: 64, r: 12, t: props.title ? 34 : 26, b: 40 } };
  const max = Math.max(...props.items.map((i) => i.value));
  const yd = props.yDomain ?? [0, max * 1.15 || 1];
  const y = linear(yd, [f.H - f.M.b, f.M.t]);
  const band = (f.W - f.M.l - f.M.r) / props.items.length;
  const bw = band * 0.56;
  const x = linear([0, 1], [0, 1]);
  const clampY = (v: number) => Math.min(f.H - f.M.b, Math.max(f.M.t, y(v)));
  return (
    <div className="chart" ref={ref}>
      <svg viewBox={`0 0 ${f.W} ${f.H}`} role="img" aria-label={props.title ?? props.yLabel}>
        {props.title && <text x={f.W / 2} y={14} textAnchor="middle" className="label-strong">{props.title}</text>}
        <Axes f={f} x={x} y={y} yTicks={niceTicks(yd[0], yd[1], 4)} yLabel={props.yLabel} />
        {props.items.map((it, i) => {
          const cx = f.M.l + band * i + band / 2;
          const top = clampY(it.value);
          return (
            <g key={it.label}>
              <rect x={cx - bw / 2} y={top} width={bw} height={f.H - f.M.b - top} rx={6} fill={it.color} className="grow-y">
                <title>{`${it.label} : ${it.text ?? it.value}`}</title>
              </rect>
              <text x={cx} y={f.H - f.M.b + 18} textAnchor="middle" className="label-strong">{it.label}</text>
              {it.text && (
                <WrappedText x={cx} y={props.textInside ? top + 18 : top - 8} width={props.textInside ? bw : band}
                             text={it.text} up={!props.textInside} fill={props.textInside ? "#fff" : undefined} />
              )}
            </g>
          );
        })}
      </svg>
    </div>
  );
}

/** Barres horizontales avec texte à droite de la barre. */
export function HBarChart(props: {
  items: { label: string; value: number; color: string; text: string }[];
  xMax: number;
  xLabel: string;
}) {
  const { ref, W } = useChart(640);
  const narrow = W < 480; // libellé au-dessus de la barre
  const f: Frame = { W, H: 300, M: { l: narrow ? 4 : 150, r: 20, t: 16, b: 44 } };
  const x = linear([0, props.xMax], [f.M.l, f.W - f.M.r]);
  const band = (f.H - f.M.t - f.M.b) / props.items.length;
  return (
    <div className="chart" ref={ref}>
      <svg viewBox={`0 0 ${f.W} ${f.H}`} role="img" aria-label={props.xLabel}>
        {niceTicks(0, props.xMax, narrow ? 3 : 5).map((t) => (
          <g key={t}>
            <line className="gridline" x1={x(t)} x2={x(t)} y1={f.M.t} y2={f.H - f.M.b} />
            <text x={x(t)} y={f.H - f.M.b + 18} textAnchor="middle">{tickLabel(t)}</text>
          </g>
        ))}
        <text x={(f.M.l + f.W - f.M.r) / 2} y={f.H - 6} textAnchor="middle">{props.xLabel}</text>
        {props.items.map((it, i) => {
          const cy = f.M.t + band * i + band * (narrow ? 0.64 : 0.5);
          const w = Math.max(x(it.value) - x(0), 2);
          const outside = x(0) + w + 8 + it.text.length * 6.2 < f.W;
          return (
            <g key={it.label}>
              <text x={narrow ? f.M.l : f.M.l - 10} y={narrow ? cy - band * 0.3 - 8 : cy + 4} textAnchor={narrow ? "start" : "end"} className="label-strong">{it.label}</text>
              <rect x={x(0)} y={cy - band * (narrow ? 0.24 : 0.3)} width={w} height={band * (narrow ? 0.48 : 0.6)} rx={6} fill={it.color} className="grow-x">
                <title>{`${it.label} : ${it.text}`}</title>
              </rect>
              <text x={outside ? x(0) + w + 8 : x(0) + w - 10} y={cy + 4} textAnchor={outside ? "start" : "end"}
                    className="label-strong" style={outside ? undefined : { fill: "#fff" }}>
                {it.text}
              </text>
            </g>
          );
        })}
      </svg>
    </div>
  );
}

/** Graphique en cascade (waterfall) : un total, des retraits, un total final. */
export function WaterfallChart(props: {
  steps: { label: string; value: number; kind: "absolute" | "relative" | "total"; text: string }[];
  colors: { absolute: string; decrease: string; total: string };
}) {
  const { ref, W } = useChart(900);
  const narrow = W < 640; // libellés sur plusieurs lignes
  const f: Frame = { W, H: narrow ? 360 : 340, M: { l: narrow ? 46 : 64, r: narrow ? 4 : 16, t: 30, b: narrow ? 86 : 46 } };
  let running = 0;
  const bars = props.steps.map((s) => {
    let from = 0, to = 0;
    if (s.kind === "absolute") { from = 0; to = s.value; running = s.value; }
    else if (s.kind === "relative") { from = running; to = running + s.value; running = to; }
    else { from = 0; to = running; }
    return { ...s, from, to };
  });
  const max = Math.max(...bars.map((b) => Math.max(b.from, b.to)));
  const y = linear([0, max * 1.12], [f.H - f.M.b, f.M.t]);
  const band = (f.W - f.M.l - f.M.r) / bars.length;
  const bw = band * 0.55;
  return (
    <div className="chart" ref={ref}>
      <svg viewBox={`0 0 ${f.W} ${f.H}`} role="img" aria-label="Entonnoir de filtrage">
        <Axes f={f} x={linear([0, 1], [0, 1])} y={y} yTicks={niceTicks(0, max * 1.12, 5)} />
        {bars.map((b, i) => {
          const cx = f.M.l + band * i + band / 2;
          const top = y(Math.max(b.from, b.to));
          const h = Math.max(Math.abs(y(b.from) - y(b.to)), 2);
          const color = b.kind === "total" ? props.colors.total : b.kind === "absolute" ? props.colors.absolute : props.colors.decrease;
          const next = bars[i + 1];
          return (
            <g key={b.label}>
              <rect x={cx - bw / 2} y={top} width={bw} height={h} rx={4} fill={color} className="grow-y" style={{ transitionDelay: `${i * 180}ms` }}>
                <title>{`${b.label} : ${b.text}`}</title>
              </rect>
              {next && (
                <line x1={cx + bw / 2} x2={cx + band - bw / 2} y1={y(b.to)} y2={y(b.to)} stroke="var(--axis)" strokeDasharray="3 3" />
              )}
              <text x={cx} y={top - 8} textAnchor="middle" className="label-strong">{b.text}</text>
              <WrappedText x={cx} y={f.H - f.M.b + 18} width={band} text={b.label} />
            </g>
          );
        })}
      </svg>
    </div>
  );
}

/** Anneau (donut) avec légende et texte central. */
export function DonutChart(props: {
  slices: { label: string; value: number; color: string }[];
  center?: ReactNode;
  centerSub?: string;
}) {
  const total = props.slices.reduce((s, x) => s + x.value, 0);
  const R = 100, r = 68, C = 120;
  let angle = -Math.PI / 2;
  const arcs = props.slices.map((s) => {
    const a0 = angle;
    const a1 = angle + (s.value / total) * Math.PI * 2;
    angle = a1;
    const large = a1 - a0 > Math.PI ? 1 : 0;
    const p = (rad: number, a: number) => `${C + rad * Math.cos(a)},${C + rad * Math.sin(a)}`;
    const d = `M${p(R, a0)} A${R},${R} 0 ${large} 1 ${p(R, a1)} L${p(r, a1)} A${r},${r} 0 ${large} 0 ${p(r, a0)} Z`;
    const mid = (a0 + a1) / 2;
    return { ...s, d, mid, share: s.value / total };
  });
  return (
    <div style={{ display: "grid", gap: 12, justifyItems: "center" }}>
      <svg viewBox="0 0 240 240" className="donut" style={{ width: "100%", maxWidth: 260 }} role="img" aria-label="Répartition">
        {arcs.map((a) => (
          <g key={a.label}>
            <path d={a.d} fill={a.color} stroke="var(--surface)" strokeWidth={2}>
              <title>{`${a.label} : ${int(a.value)}`}</title>
            </path>
            <text x={C + ((R + r) / 2) * Math.cos(a.mid)} y={C + ((R + r) / 2) * Math.sin(a.mid) + 4}
                  textAnchor="middle" style={{ fill: "#fff", fontSize: 11, fontWeight: 600 }}>
              {`${nfDec(1).format(a.share * 100)} %`}
            </text>
          </g>
        ))}
        {props.center && (
          <text x={C} y={C + (props.centerSub ? 2 : 6)} textAnchor="middle"
                style={{ fontFamily: "var(--font-display)", fontSize: 22, fontWeight: 600, fill: "var(--text-primary)" }}>
            {props.center}
          </text>
        )}
        {props.centerSub && (
          <text x={C} y={C + 20} textAnchor="middle" style={{ fontSize: 11, fill: "var(--text-secondary)" }}>{props.centerSub}</text>
        )}
      </svg>
      <Legend items={props.slices.map((s) => ({ label: s.label, color: s.color }))} />
    </div>
  );
}

/** Histogrammes superposés (mêmes classes pour toutes les séries). */
export function HistogramChart(props: {
  edges: number[];
  series: { name: string; counts: number[]; color: string; opacity?: number }[];
  xLabel?: string;
  yLabel?: string;
  markers?: { value: number; color: string; label: string; dashed?: boolean }[];
  title?: string;
  height?: number;
}) {
  const { ref, W } = useChart(640, 240);
  const f: Frame = { W, H: props.height ?? 280, M: { l: 64, r: 14, t: props.title ? 30 : 12, b: props.xLabel ? 46 : 30 } };
  const e0 = props.edges[0], e1 = props.edges[props.edges.length - 1];
  const max = Math.max(...props.series.flatMap((s) => s.counts));
  const x = linear([e0, e1], [f.M.l, f.W - f.M.r]);
  const y = linear([0, max * 1.08 || 1], [f.H - f.M.b, f.M.t]);
  return (
    <div className="chart" ref={ref}>
      <svg viewBox={`0 0 ${f.W} ${f.H}`} role="img" aria-label={props.title ?? "Histogramme"}>
        {props.title && <text x={f.W / 2} y={16} textAnchor="middle" className="label-strong">{props.title}</text>}
        <Axes f={f} x={x} y={y} xTicks={niceTicks(e0, e1, W < 480 ? 4 : 5)} yTicks={niceTicks(0, max * 1.08 || 1, 4)} xLabel={props.xLabel} yLabel={props.yLabel} />
        {props.series.map((s) => (
          <g key={s.name}>
            {s.counts.map((c, i) => {
              const x0 = x(props.edges[i]), x1 = x(props.edges[i + 1]);
              return (
                <rect key={i} x={x0 + 0.5} y={y(c)} width={Math.max(x1 - x0 - 1, 0.5)} height={f.H - f.M.b - y(c)}
                      fill={s.color} fillOpacity={s.opacity ?? 1} className="grow-y">
                  <title>{`${s.name} · [${nfDec(3).format(props.edges[i])} ; ${nfDec(3).format(props.edges[i + 1])}[ : ${int(c)} pixels`}</title>
                </rect>
              );
            })}
          </g>
        ))}
        {props.markers?.map((m) => (
          <line key={m.label} x1={x(m.value)} x2={x(m.value)} y1={f.M.t} y2={f.H - f.M.b} stroke={m.color}
                strokeWidth={2} strokeDasharray={m.dashed ? "6 4" : undefined} />
        ))}
      </svg>
      {props.markers && <Legend items={props.markers.map((m) => ({ label: m.label, color: m.color }))} />}
    </div>
  );
}
