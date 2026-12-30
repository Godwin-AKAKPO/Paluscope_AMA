// Phase 3 · Points 1 à 3 : PCA, groupes et images atypiques, sur les images NIH.
import { useState } from "react";
import { Comment, Segmented } from "../../components/ui";
import { int, pct } from "../../lib/format";
import { Legend, ScatterChart } from "../charts";
import { Kpi, KpiRow, PhaseIntro, SectionTitle } from "../ui";
import { COLORS, P3, WithData, type Phase3Data } from "./data";

const PATIENT_COLORS = ["#9e1b32", "#2a78d6", "#e08a00", "#1f8a5b", "#7b4bb7", "#5f5a55"];

export function Phase3Explore() {
  return (
    <>
      <PhaseIntro
        eyebrow="Phase 3 · Étape 1"
        title="Explorer NIH sans les étiquettes"
        subtitle="Sans dire à l'ordinateur quelles cellules sont parasitées, qu'est-ce qui les sépare le plus : le parasite, ou la lame du patient ?"
      />
      <WithData>{(d) => <Content d={d} />}</WithData>
    </>
  );
}

function Content({ d }: { d: Phase3Data }) {
  const e = d.explore;
  const [view, setView] = useState<"class" | "patient">("class");
  const byClass = view === "class";
  const rates = Object.values(e.kmeans2.positive_rate).sort((a, b) => b - a);
  const [first, second] = e.families.groups;
  const groups = e.atypical.test_errors.groups;
  const missed = groups["parasites manqués"];
  const alarms = groups["fausses alertes"];

  return (
    <>
      <KpiRow>
        <Kpi label="Cellules explorées" value={int(e.n_cells)} badge="Entraînement NIH" tone="raw" />
        <Kpi label="Patients" value={int(e.n_patients)} badge="Aucun du groupe de test" tone="raw" />
        <Kpi label="Familles de lames" value={e.families.groups.length} badge="Rose et gris-violet" />
        <Kpi label="Images atypiques" value={int(e.atypical.n_total)} badge="À examiner à l'œil" tone="rej" />
      </KpiRow>

      <section className="card">
        <SectionTitle sub="Chaque point est une cellule. Deux points proches sont deux cellules aux mesures proches.">
          1. La carte des cellules (PCA)
        </SectionTitle>
        <Segmented
          label="Couleur des points"
          value={view}
          onChange={setView}
          options={[{ value: "class", label: "Par classe" }, { value: "patient", label: "Par patient" }]}
        />
        <Legend
          items={byClass
            ? [{ label: "Parasitée", color: COLORS.ouganda }, { label: "Saine", color: COLORS.nih }]
            : d.pca.patients.map((p, i) => ({ label: `Patient ${p}`, color: PATIENT_COLORS[i] }))}
        />
        <ScatterChart
          key={view}
          points={byClass ? d.pca.by_class : d.pca.by_patient}
          colors={byClass ? [COLORS.nih, COLORS.ouganda] : PATIENT_COLORS}
          xLabel="Axe 1 : contraste et texture"
          yLabel="Axe 2 : couleur"
        />
        <div className="table-wrap">
          <table className="wrap-table">
            <thead><tr><th>Part expliquée</th><th className="num">Par la classe</th><th className="num">Par le patient</th></tr></thead>
            <tbody>
              {e.axes.map((a) => (
                <tr key={a.axis}><td>Axe {a.axis}</td><td className="num">{pct(a.eta2_label, 0)}</td><td className="num"><b>{pct(a.eta2_patient, 0)}</b></td></tr>
              ))}
            </tbody>
          </table>
        </div>
        <Comment>
          Sur les trois premiers axes, le patient pèse plus que le parasite. Un modèle <b>pourrait</b> donc s'appuyer
          sur la teinte de la lame. C'est pour cela qu'il faut le tester ailleurs.
        </Comment>
      </section>

      <section className="card">
        <SectionTitle>2. Les groupes qui se forment seuls</SectionTitle>
        <div className="grid-2 tight">
          <div>
            <h3>Deux groupes de cellules (K-Means)</h3>
            <p>
              L'un contient {pct(rates[0], 0)} de cellules parasitées, l'autre {pct(rates[1], 0)}. Le parasite se voit
              donc en partie tout seul, mais les groupes restent flous.
            </p>
          </div>
          <div>
            <h3>Deux familles de lames</h3>
            <p>
              {first.n_patients} patients ont des lames roses, dont {first.n_infected} infectés.{" "}
              {second.n_patients} ont des lames gris-violet, dont {second.n_infected} infectés.
            </p>
          </div>
        </div>
        <Comment label="À surveiller">
          Dans ces données, la couleur de la lame renseigne un peu sur l'infection, sans raison biologique démontrée.
          C'est un raccourci possible pour le modèle. Rien ne prouve ici qu'il l'utilise.
        </Comment>
      </section>

      <section className="card">
        <SectionTitle sub="Les 12 plus éloignées des autres.">3. Les images atypiques</SectionTitle>
        <div className="crop-grid">
          {d.atypical.map((a) => (
            <figure key={a.file} className="crop">
              <img src={`${P3}/${a.file}`} alt={`Cellule atypique numéro ${a.rank}`} loading="lazy" />
              <figcaption><b>n° {a.rank}</b> · étiquetée {a.label ? "parasitée" : "saine"}<br />{a.hint}</figcaption>
            </figure>
          ))}
        </div>
        <Comment>
          Paquets de cellules mal découpés, taches de colorant, cellules qui évoquent des globules blancs : c'est une
          première impression, à confirmer. Elles n'expliquent pas l'essentiel des erreurs du test NIH :{" "}
          {missed.n_atypical} des {missed.n} parasites manqués et {alarms.n_atypical} des {alarms.n} fausses alertes.
        </Comment>
      </section>
    </>
  );
}
