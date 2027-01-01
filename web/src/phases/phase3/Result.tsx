// Phase 3 · Le résultat : le modèle appris sur NIH, testé tel quel sur des photos d'Ouganda.
import { Comment } from "../../components/ui";
import { int, pct } from "../../lib/format";
import { HBarChart } from "../charts";
import { Callout, InfoPanel, Kpi, KpiRow, PhaseIntro, SectionTitle } from "../ui";
import { COLORS, deviceName, WithData, type Phase3Data } from "./data";

export function Phase3Result() {
  return (
    <>
      <PhaseIntro
        eyebrow="Phase 3 · Le résultat"
        title="Notre modèle marche-t-il hors de son laboratoire ?"
        subtitle="Le modèle a appris sur les images du NIH (Bangladesh). On l'essaie sur des photos d'un hôpital d'Ouganda, sans rien réapprendre et sans changer son seuil."
      />
      <WithData>{(d) => <Content d={d} />}</WithData>
    </>
  );
}

function Content({ d }: { d: Phase3Data }) {
  const nih = d.results["NIH (test)"];
  const uga = d.results.externe;
  const norm = d.results["externe normalisé"];
  const c = d.counts;
  const bar = (label: string, s: { sensitivity: number }, color: string) => ({
    label, value: s.sensitivity * 100, color, text: pct(s.sensitivity),
  });

  return (
    <>
      <KpiRow>
        <Kpi label="Parasites détectés, NIH" value={pct(nih.sensitivity)} badge="Là où il a appris" tone="raw" />
        <Kpi label="Parasites détectés, Ouganda" value={pct(uga.sensitivity)} badge="Jamais vu, sans réglage" tone="rej" />
        <Kpi label="Photos utilisées" value={int(c.fields_used)} badge={`sur ${int(c.fields)} photos`} />
        <Kpi label="Cellules testées" value={int(c.cells)} badge={`dont ${int(c.per_class.Parasitized)} parasitées`} />
      </KpiRow>

      <section className="card">
        <SectionTitle>Parasite ou laboratoire : qu'a-t-il appris ?</SectionTitle>
        <p>
          <b>Surtout le parasite.</b> Dans un autre pays, avec d'autres téléphones, il détecte encore{" "}
          {pct(uga.sensitivity, 0)} des cellules parasitées qu'on lui montre. Mais il reste habitué aux taches des images du NIH.
        </p>
        <HBarChart
          xMax={100}
          xLabel="Cellules parasitées détectées (%)"
          items={[
            bar("NIH (test)", nih, COLORS.nih),
            bar("Ouganda", uga, COLORS.ouganda),
            ...Object.entries(d.by_device).map(([k, s]) => bar(deviceName(k), s, COLORS.soft)),
            bar("Couleurs corrigées", norm, COLORS.grey),
          ]}
        />
        <Comment>
          Le résultat change selon le téléphone, sans que l'on sache encore pourquoi : les photos Samsung sont moins
          définies, mais les lames peuvent aussi être différentes. Rapprocher les couleurs de celles du NIH aggrave
          le résultat : cette méthode efface une partie du signal.
        </Comment>
      </section>

      <section className="card">
        <SectionTitle>Pourquoi baisse-t-il ?</SectionTitle>
        <InfoPanel>
          <p>
            <b>Cause la plus probable :</b> la tache du parasite est plus petite et moins contrastée en Ouganda. Elle
            occupe {pct(d.drift.chrom_area_ratio.median_other_parasitized)} de la cellule, contre{" "}
            {pct(d.drift.chrom_area_ratio.median_nih_parasitized)} au NIH.
          </p>
          <p>
            <b>Changer le seuil ne suffirait pas :</b> avec autant de cellules saines reconnues qu'au NIH, il ne
            détecterait que {pct(d.checks.sensitivity_at_nih_specificity, 0)} des parasites.
          </p>
        </InfoPanel>
        <p><a href="#p3-erreurs">Voir la dérive et les erreurs en images</a></p>
      </section>

      <section className="card">
        <SectionTitle>Tous les scores</SectionTitle>
        <div className="table-wrap">
          <table>
            <thead>
              <tr><th>Critère</th><th className="num">NIH</th><th className="num">Ouganda</th></tr>
            </thead>
            <tbody>
              <tr><td>Sensibilité</td><td className="num">{pct(nih.sensitivity)}</td><td className="num"><b>{pct(uga.sensitivity)}</b></td></tr>
              <tr><td>Spécificité *</td><td className="num">{pct(nih.specificity)}</td><td className="num">{pct(uga.specificity)}</td></tr>
              <tr><td>Précision *</td><td className="num">{pct(nih.precision)}</td><td className="num">{pct(uga.precision)}</td></tr>
              <tr><td>ROC-AUC *</td><td className="num">{pct(nih.roc_auc)}</td><td className="num">{pct(uga.roc_auc)}</td></tr>
            </tbody>
          </table>
        </div>
        <p className="muted small">
          * À lire avec prudence pour l'Ouganda : certaines « fausses alertes » sont peut-être de vrais parasites non
          annotés. La précision baisse aussi parce que les cellules parasitées y sont bien plus rares.
        </p>
        <Callout tone="warning">
          Le découpage des photos perd {pct(c.parasite_cells_lost / c.parasite_cells_annotated, 0)} des cellules
          parasitées avant même le modèle. En les comptant, la chaîne complète en détecte{" "}
          <b>{pct(uga.tp / c.parasite_cells_annotated, 0)}</b>.
        </Callout>
        <p className="muted small">Outil de recherche et de formation : ces résultats ne permettent aucun diagnostic.</p>
      </section>
    </>
  );
}
