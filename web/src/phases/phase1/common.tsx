// Éléments communs aux 6 étapes de la Phase 1 : chargement, tableau, panneau latéral.
import type { ReactNode } from "react";
import { Loading } from "../../components/ui";
import { int } from "../../lib/format";
import { totals, usePhase1Data, type Phase1Data } from "./data";

/** Affiche le contenu une fois data.json chargé. */
export function WithData({ children }: { children: (d: Phase1Data) => ReactNode }) {
  const q = usePhase1Data();
  if (!q.data) return <Loading error={q.error} isLoading={q.isLoading} />;
  return <>{children(q.data)}</>;
}

const nf = (d: number) => new Intl.NumberFormat("fr-FR", { maximumFractionDigits: d });

/** Tableau simple (équivalent de st.dataframe). */
export function DataTable(props: { columns: string[]; rows: Record<string, unknown>[]; digits?: number }) {
  const show = (v: unknown) =>
    v == null ? "—" : typeof v === "number" ? (Number.isInteger(v) ? int(v) : nf(props.digits ?? 6).format(v)) : String(v);
  return (
    <div className="table-wrap">
      <table>
        <thead>
          <tr>{props.columns.map((c) => <th key={c}>{c}</th>)}</tr>
        </thead>
        <tbody>
          {props.rows.map((r, i) => (
            <tr key={i}>{props.columns.map((c) => <td key={c}>{show(r[c])}</td>)}</tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}

/** Panneau de la barre latérale : périmètre global du projet (comme dans app.py). */
export function Phase1SidebarPanel() {
  const q = usePhase1Data();
  const t = totals(q.data);
  return (
    <div className="side-panel">
      <p className="side-panel-title">Phase 1 : Data et feature engineering</p>
      <p className="side-label"><b>Périmètre global du projet</b></p>
      <ul className="side-list small">
        <li><b>Source :</b> NIH Malaria (Kaggle)</li>
        <li><b>Volume brut :</b> <code>{int(t.raw)}</code> fichiers</li>
        <li><b>Volume nettoyé :</b> <code>{int(t.clean)}</code> images</li>
        <li><b>Descripteurs extraits :</b> <code>85 features</code></li>
        <li><b>Partitionnement :</b> <code>70% / 15% / 15%</code></li>
      </ul>
      <p className="muted small"><b>Conformité déontologique :</b> Aucun modèle de classification ni entraînement deep learning en Phase 1. Traitements d'ingénierie et de descripteurs tabulaires purs.</p>
    </div>
  );
}

export const pct2 = (x: number, d = 2) => `${nf(d).format(x)} %`;
