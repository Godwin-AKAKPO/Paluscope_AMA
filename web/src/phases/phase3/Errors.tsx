// Phase 3 · Points 6 à 8 : ce qui a changé entre NIH et l'Ouganda, et les erreurs du modèle.
import { useState } from "react";
import { Comment, Segmented } from "../../components/ui";
import { fmt, int, pct } from "../../lib/format";
import { HistogramChart, Legend, ScatterChart } from "../charts";
import { Callout, Kpi, KpiRow, PhaseIntro, SectionTitle } from "../ui";
import { COLORS, deviceName, P3, WithData, type Phase3Data } from "./data";

export function Phase3Errors() {
  return (
    <>
      <PhaseIntro
        eyebrow="Phase 3 · Étape 3"
        title="Ce qui a changé, et les erreurs"
        subtitle="La dérive mesure l'écart entre les images connues du modèle et les nouvelles. Les erreurs montrent si cet écart le gêne."
      />
      <WithData>{(d) => <Content d={d} />}</WithData>
    </>
  );
}

type Kind = "missed" | "false_alarm" | "found";
const EXPLAIN: Record<Kind, string> = {
  missed: "Cellules annotées parasitées que le modèle a jugées saines.",
  false_alarm: "Cellules sans annotation que le modèle a jugées parasitées. Certaines sont peut-être de vrais parasites non annotés.",
  found: "Pour comparer : des cellules parasitées bien détectées.",
};

function Content({ d }: { d: Phase3Data }) {
  const [kind, setKind] = useState<Kind>("missed");
  const u = d.results.externe;
  const count = { missed: u.fn, false_alarm: u.fp, found: u.tp }[kind];
  const datasets = [{ label: "NIH", color: COLORS.nih }, { label: "Ouganda", color: COLORS.ouganda }];
  const hist = (key: "chrom_area_ratio" | "chrom_a_shift", title: string, xLabel: string) => (
    <HistogramChart
      title={title}
      edges={d.histograms[key].edges}
      xLabel={xLabel}
      yLabel="% des cellules"
      series={[
        { name: "NIH", counts: d.histograms[key].nih, color: COLORS.nih, opacity: 0.6 },
        { name: "Ouganda", counts: d.histograms[key].ouganda, color: COLORS.ouganda, opacity: 0.6 },
      ]}
    />
  );
  const row = (label: string, key: keyof Phase3Data["drift"], show: (v: number) => string) => {
    const r = d.drift[key];
    return (
      <tr>
        <td>{label}</td>
        <td className="num">{show(r.median_nih_parasitized)}</td>
        <td className="num"><b>{show(r.median_other_parasitized)}</b></td>
      </tr>
    );
  };

  return (
    <>
      <KpiRow>
        <Kpi label="Parasites manqués" value={int(u.fn)} badge={`sur ${int(u.tp + u.fn)} parasitées`} tone="rej" />
        <Kpi label="Fausses alertes" value={int(u.fp)} badge={`sur ${int(u.fp + u.tn)} sans annotation`} tone="rej" />
        <Kpi label="Tache repérée" value={pct(d.checks.spot_rate_parasitized, 0)} badge="des cellules parasitées" />
        <Kpi label="Erreurs à examiner" value={int(d.n_errors)} badge="Un échantillon suffit" tone="raw" />
      </KpiRow>

      <section className="card">
        <SectionTitle sub="Cellules parasitées seulement.">1. La tache du parasite n'est pas la même</SectionTitle>
        <Legend items={datasets} />
        <div className="chart-grid">
          {hist("chrom_area_ratio", "Taille de la tache", "Part de la cellule (%)")}
          {hist("chrom_a_shift", "Écart de couleur avec la cellule", "Écart vers le rouge (a*)")}
        </div>
        <p className="muted small">La première et la dernière barre regroupent aussi les valeurs au-delà de l'axe.</p>
        <div className="table-wrap">
          <table className="wrap-table">
            <thead><tr><th>Valeur médiane</th><th className="num">NIH</th><th className="num">Ouganda</th></tr></thead>
            <tbody>
              {row("Part de la cellule occupée par la tache", "chrom_area_ratio", (v) => pct(v))}
              {row("Écart de couleur de la tache", "chrom_a_shift", (v) => fmt(v, 1))}
              {row("Contraste du point le plus sombre", "chrom_darkest_z", (v) => fmt(v, 1))}
            </tbody>
          </table>
        </div>
        <Comment>
          Les taches ougandaises sont plus petites et moins marquées. Le modèle repère presque toujours une tache, mais
          il la juge moins bien : quand une tache est présente, son ROC-AUC passe de {fmt(d.checks.auc_with_spot_nih)} à{" "}
          {fmt(d.checks.auc_with_spot)}. C'est un lien fort, pas encore une preuve de cause.
        </Comment>
      </section>

      <section className="card">
        <SectionTitle sub="Carte apprise sur NIH, où l'on place ensuite les cellules ougandaises.">2. Les deux jeux sur la même carte</SectionTitle>
        <Legend items={datasets} />
        <ScatterChart points={d.pca.by_dataset} colors={[COLORS.nih, COLORS.ouganda]} xLabel="Axe 1 : contraste et texture" yLabel="Axe 2 : couleur" />
        <p className="muted small">
          900 cellules tirées au hasard dans chaque jeu. Les mesures les plus décalées sont des textures fines, mais elles
          comptent très peu dans la décision, et notre découpage suffit déjà à les décaler.
        </p>
      </section>

      <section className="card">
        <SectionTitle sub="12 cellules tirées au hasard dans chaque catégorie, pas les pires cas.">3. Les erreurs en images</SectionTitle>
        <Segmented
          label="Type de cellules"
          value={kind}
          onChange={setKind}
          options={[{ value: "missed", label: "Manqués" }, { value: "false_alarm", label: "Fausses alertes" }, { value: "found", label: "Bien trouvés" }]}
        />
        <p className="muted small">{EXPLAIN[kind]} Total : {int(count)}.</p>
        <div className="crop-grid">
          {d.errors[kind].map((e) => (
            <figure key={e.file} className="crop">
              <img src={`${P3}/${e.file}`} alt={`Cellule ougandaise, score ${fmt(e.score, 2)}`} />
              <figcaption>Score <b>{fmt(e.score, 2)}</b><br />{deviceName(e.device)}</figcaption>
            </figure>
          ))}
        </div>
        <Callout tone="warning">
          Reste à faire : l'équipe examine un échantillon d'erreurs et note leur cause, puis un biologiste dit si
          certaines fausses alertes sont de vrais parasites.
        </Callout>
      </section>
    </>
  );
}
