// Le tableau récapitulatif : tous les chiffres des graphiques, lisibles d'un coup
// d'œil et copiables. C'est aussi la version accessible des graphiques.
import type { ModelCard } from "../api/client";
import { CRITERIA } from "../lib/criteria";
import { fmt, int } from "../lib/format";
import { modelColor } from "../lib/models";
import type { Partition } from "./CriteriaStrips";

/** "{'C': 0.1}" → "C=0.1" ; None (Python) s'affiche « aucune ». */
function params(p: Record<string, unknown>): string {
  return Object.entries(p)
    .map(([k, v]) => `${k}=${v === null ? "aucune" : String(v)}`)
    .join(", ");
}

export function ResultsTable(props: { cards: ModelCard[]; partition: Partition; championId: string }) {
  // Pour chaque critère, la meilleure valeur est mise en gras.
  const best = Object.fromEntries(
    CRITERIA.map((c) => [
      c.key,
      Math.max(...props.cards.map((k) => k.evaluation[props.partition].metrics[c.key])),
    ]),
  );
  return (
    <div className="table-wrap">
      <table>
        <thead>
          <tr>
            <th>Modèle</th>
            {CRITERIA.map((c) => <th key={c.key}>{c.label.replace(" (rappel)", "")}</th>)}
            <th>VP</th><th>FN</th><th>FP</th><th>VN</th>
            <th>Seuil</th>
            <th>Entraînement</th>
            <th style={{ textAlign: "left" }}>Hyperparamètres retenus</th>
          </tr>
        </thead>
        <tbody>
          {props.cards.map((c) => {
            const m = c.evaluation[props.partition].metrics;
            return (
              <tr key={c.model_id}>
                <td>
                  <span className="legend-item">
                    <i className="swatch" style={{ background: modelColor(c.model_id) }} />
                    {c.display_name}{c.model_id === props.championId ? " ★" : ""}
                  </span>
                </td>
                {CRITERIA.map((k) => (
                  <td key={k.key} style={{ fontWeight: m[k.key] === best[k.key] ? 700 : 400 }}>
                    {fmt(m[k.key])}
                  </td>
                ))}
                <td>{int(m.tp)}</td><td>{int(m.fn)}</td><td>{int(m.fp)}</td><td>{int(m.tn)}</td>
                <td>{fmt(c.threshold.value)}</td>
                <td>{int(Math.round(c.training_seconds))} s</td>
                <td style={{ textAlign: "left" }}>
                  <code>{params(c.hyperparameters.selected as Record<string, unknown>)}</code>
                </td>
              </tr>
            );
          })}
        </tbody>
      </table>
      <p className="muted small" style={{ marginTop: 8 }}>
        En gras : la meilleure valeur de chaque critère. ★ : champion, choisi sur le ROC-AUC de
        validation (jamais sur le test).
      </p>
    </div>
  );
}
