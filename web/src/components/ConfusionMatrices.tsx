// Les matrices de confusion des 6 modèles, côte à côte.
//
// Lignes = la réalité (étiquette de l'expert), colonnes = la décision du modèle.
//   VP : parasitée et détectée          FN : parasitée mais manquée
//   FP : saine mais déclarée parasitée  VN : saine et déclarée saine
//
// L'intensité du carmin suit la part de la ligne : une case foncée sur la diagonale
// est bonne, une case foncée hors diagonale signale beaucoup d'erreurs.
// Toutes les matrices utilisent la même échelle de couleur, pour être comparables.
import type { Metrics, ModelCard } from "../api/client";
import { int, pct } from "../lib/format";
import { modelColor } from "../lib/models";
import type { Partition } from "./CriteriaStrips";

/** Couleur de fond selon la part de la ligne (0 → clair, 1 → foncé). */
function shade(share: number): { bg: string; fg: string } {
  // 5 paliers d'une seule teinte (carmin). Le texte passe en blanc sur les paliers foncés.
  if (share >= 0.9) return { bg: "var(--seq-4)", fg: "#fff" };
  if (share >= 0.5) return { bg: "var(--seq-3)", fg: "#fff" };
  if (share >= 0.1) return { bg: "var(--seq-2)", fg: "var(--text-primary)" };
  return { bg: "var(--seq-1)", fg: "var(--text-primary)" };
}

function Cell(props: { n: number; rowTotal: number; tag: string; meaning: string }) {
  const share = props.n / props.rowTotal;
  const { bg, fg } = shade(share);
  return (
    <div
      className="cm-cell"
      style={{ background: bg, color: fg }}
      title={`${props.meaning} : ${int(props.n)} cellules, soit ${pct(share)} de la ligne`}
    >
      <span className="n">{int(props.n)}</span>
      <span className="tag">
        {props.tag} · {pct(share)}
      </span>
    </div>
  );
}

function Matrix({ card, m, isChampion }: { card: ModelCard; m: Metrics; isChampion: boolean }) {
  const pos = m.tp + m.fn; // cellules réellement parasitées
  const neg = m.tn + m.fp; // cellules réellement saines
  return (
    <div className="cm">
      <div className="cm-title">
        <i className="swatch" style={{ background: modelColor(card.model_id) }} />
        {card.display_name}
        {isChampion ? " ★" : ""}
      </div>
      <div className="cm-grid">
        <div />
        <div className="hdr">Décision : parasitée</div>
        <div className="hdr">Décision : saine</div>

        <div className="rowhdr">Réalité : parasitée ({int(pos)})</div>
        <Cell n={m.tp} rowTotal={pos} tag="VP" meaning="Vrais positifs (parasitées détectées)" />
        <Cell n={m.fn} rowTotal={pos} tag="FN" meaning="Faux négatifs (parasitées manquées)" />

        <div className="rowhdr">Réalité : saine ({int(neg)})</div>
        <Cell n={m.fp} rowTotal={neg} tag="FP" meaning="Faux positifs (saines déclarées parasitées)" />
        <Cell n={m.tn} rowTotal={neg} tag="VN" meaning="Vrais négatifs (saines reconnues)" />
      </div>
    </div>
  );
}

export function ConfusionMatrices(props: {
  cards: ModelCard[];
  partition: Partition;
  championId: string;
}) {
  return (
    <div style={{ display: "grid", gap: 12 }}>
      <div className="grid-3">
        {props.cards.map((c) => (
          <Matrix
            key={c.model_id}
            card={c}
            m={c.evaluation[props.partition].metrics}
            isChampion={c.model_id === props.championId}
          />
        ))}
      </div>
      <div className="legend">
        <span className="legend-item"><i className="swatch" style={{ background: "var(--seq-1)" }} />moins de 10 % de la ligne</span>
        <span className="legend-item"><i className="swatch" style={{ background: "var(--seq-2)" }} />10 à 50 %</span>
        <span className="legend-item"><i className="swatch" style={{ background: "var(--seq-3)" }} />50 à 90 %</span>
        <span className="legend-item"><i className="swatch" style={{ background: "var(--seq-4)" }} />90 % et plus</span>
      </div>
    </div>
  );
}
