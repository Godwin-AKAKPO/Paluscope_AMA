// Page « Données » : le dataset NIH et son découpage par patient.
// Source : GET /datasets/nih_malaria (le manifest écrit par `make dataset`).
import { useState } from "react";
import { CountUp } from "../components/CountUp";
import { useChart } from "../hooks/useChart";
import { useDataset } from "../api/hooks";
import { Card, Comment, Loading, Status, Tooltip, TooltipRow } from "../components/ui";
import { int, pct } from "../lib/format";
import { linear } from "../lib/scale";

const PARTS = [
  { key: "train", label: "Train", role: "apprendre et régler les hyperparamètres" },
  { key: "val", label: "Validation", role: "fixer le seuil, choisir le champion" },
  { key: "test", label: "Test", role: "mesurer à la fin, sans rien décider" },
] as const;

/** Barres empilées : cellules parasitées / saines par partition (longueur = nombre de cellules). */
function SplitBars(props: {
  rows: Record<string, number>;
  rates: Record<string, number>;
  groups: Record<string, number>;
}) {
  const { ref, W } = useChart(1000);
  const [hover, setHover] = useState<{ i: number; x: number; y: number } | null>(null);
  const narrow = W < 640; // le texte passe au-dessus de sa barre
  const LABEL_W = narrow ? 0 : 200;
  const ROW_H = narrow ? 62 : 46;
  const BAR_H = 26;
  const max = Math.max(...PARTS.map((p) => props.rows[p.key]));
  const x = linear([0, max], [LABEL_W, W - (narrow ? 52 : 70)]);
  const H = PARTS.length * ROW_H;

  return (
    <div style={{ display: "grid", gap: 10 }}>
      <div className="legend">
        <span className="legend-item"><i className="swatch" style={{ background: "var(--seq-4)" }} />Cellules parasitées</span>
        <span className="legend-item"><i className="swatch" style={{ background: "var(--seq-2)" }} />Cellules saines</span>
      </div>
      <div className="chart" ref={ref} onMouseLeave={() => setHover(null)}>
        <svg viewBox={`0 0 ${W} ${H}`} role="img" aria-label="Cellules par partition">
          {PARTS.map((p, i) => {
            const n = props.rows[p.key];
            const nPos = Math.round(n * props.rates[p.key]);
            const cy = i * ROW_H + (narrow ? 40 : ROW_H / 2);
            const xPos = x(nPos);
            return (
              <g
                key={p.key}
                opacity={!hover || hover.i === i ? 1 : 0.4}
                onMouseMove={(e) => {
                  const box = ref.current!.getBoundingClientRect();
                  setHover({ i, x: e.clientX - box.left, y: e.clientY - box.top });
                }}
              >
                <rect x={0} y={i * ROW_H} width={W} height={ROW_H} fill="transparent" />
                <text x={0} y={narrow ? cy - 21 : cy - 2} className="label-strong">{p.label}</text>
                <text x={narrow ? W : 0} y={narrow ? cy - 21 : cy + 13} textAnchor={narrow ? "end" : "start"}>{props.groups[p.key]} patients · {pct(props.rates[p.key], 0)} parasitées</text>
                {/* 2 px d'espace entre les deux segments */}
                <rect x={x(0)} y={cy - BAR_H / 2} width={Math.max(xPos - x(0) - 1, 0)} height={BAR_H} rx={3} fill="var(--seq-4)" className="grow-x" />
                <rect x={xPos + 1} y={cy - BAR_H / 2} width={Math.max(x(n) - xPos - 1, 0)} height={BAR_H} rx={3} fill="var(--seq-2)" className="grow-x late" />
                <text x={x(n) + 8} y={cy + 4} className="label-strong">{int(n)}</text>
              </g>
            );
          })}
        </svg>
        {hover && (() => {
          const p = PARTS[hover.i];
          const n = props.rows[p.key];
          const nPos = Math.round(n * props.rates[p.key]);
          return (
            <Tooltip x={hover.x} y={hover.y} width={ref.current?.clientWidth ?? W}>
              <div className="t-title">{p.label}</div>
              <div className="muted" style={{ marginBottom: 4 }}>Rôle : {p.role}</div>
              <TooltipRow label="Patients" value={props.groups[p.key]} />
              <TooltipRow label="Cellules" value={int(n)} />
              <TooltipRow label="Parasitées" value={`${int(nPos)} (${pct(props.rates[p.key])})`} color="var(--seq-4)" />
              <TooltipRow label="Saines" value={int(n - nPos)} color="var(--seq-2)" />
            </Tooltip>
          );
        })()}
      </div>
    </div>
  );
}

export function DataPage() {
  const { data, isLoading, error } = useDataset("nih_malaria");
  if (!data) return <Loading error={error} isLoading={isLoading} />;

  const split = data.split!;
  const counts = data.counts;
  const leaked = split.leaked_groups.length;

  return (
    <>
      <div className="page-intro">
        <h1>{data.catalog.name}</h1>
        <p className="muted">{data.catalog.acquisition}</p>
      </div>

      <div className="tiles">
        <div className="tile"><span className="value"><CountUp value={int(counts.eligible)} /></span><span className="label">cellules utilisées</span></div>
        <div className="tile"><span className="value"><CountUp value={counts.patients} /></span><span className="label">patients ({(data.catalog.cohort ?? "").replace(/^\d+ patients : /, "")})</span></div>
        <div className="tile"><span className="value"><CountUp value={data.n_features} /></span><span className="label">features par cellule (version {data.feature_version})</span></div>
        <div className="tile"><span className="value"><CountUp value={counts.duplicates + counts.unreadable + counts.label_conflicts} /></span><span className="label">images écartées (illisibles, doublons, conflits)</span></div>
      </div>

      <Card
        title="Découpage par patient"
        subtitle={`Toutes les cellules d'un patient sont dans la même partition. Stratifié infectés / sains, ratios 70 / 15 / 15, graine ${split.seed}.`}
        actions={
          leaked === 0 ? (
            <Status kind="good">Aucun patient partagé entre partitions</Status>
          ) : (
            <Status kind="critical">{leaked} patient(s) partagé(s) : fuite de données</Status>
          )
        }
      >
        <SplitBars
          rows={split.rows_per_split as Record<string, number>}
          rates={split.positive_rate_per_split as Record<string, number>}
          groups={split.groups_per_split as Record<string, number>}
        />
        <p className="muted small">
          Les patients n'ont pas tous le même nombre de cellules : la part de cellules parasitées
          varie donc d'une partition à l'autre (38 % dans le test). La précision et le F1 en
          dépendent ; la sensibilité, la spécificité et le ROC-AUC non.
        </p>
        <Comment>
          Les trois groupes servent dans cet ordre : le <b>train</b> pour apprendre, la{" "}
          <b>validation</b> pour fixer le seuil et choisir le meilleur modèle, et le <b>test</b> en
          dernier, pour mesurer sans rien décider. Comme aucun patient n'est partagé, le test mesure
          vraiment la performance sur des patients jamais vus.
        </Comment>
      </Card>

      <Card title="Contrôle qualité par classe" subtitle="Si le contrôle qualité signalait surtout une classe, il deviendrait un indice de l'étiquette. Ce n'est pas le cas.">
        <div className="table-wrap">
          <table>
            <thead><tr><th>Classe</th><th>Acceptable</th><th>Avertissement</th><th>Rejetée</th></tr></thead>
            <tbody>
              {Object.entries(data.quality_by_class as Record<string, Record<string, number>>).map(([cls, q]) => (
                <tr key={cls}>
                  <td>{cls === "Parasitized" ? "Parasitée" : cls === "Uninfected" ? "Saine" : cls}</td>
                  <td>{int(q.ACCEPTABLE ?? 0)}</td>
                  <td>{int(q.WARNING ?? 0)}</td>
                  <td>{int(q.REJECTED ?? 0)}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
        <Comment>
          Les avertissements sont rares et touchent les deux classes : la qualité d'image n'est pas
          liée à l'étiquette. Le modèle ne peut donc pas s'appuyer sur la qualité de l'image à la
          place du parasite.
        </Comment>
      </Card>
    </>
  );
}
