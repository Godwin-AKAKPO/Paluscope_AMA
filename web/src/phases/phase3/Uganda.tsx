// Phase 3 · Points 4 et 5 : les photos ougandaises et leur découpage en cellules.
import { Comment } from "../../components/ui";
import { int, pct } from "../../lib/format";
import { Legend, WaterfallChart } from "../charts";
import { Callout, InfoPanel, Kpi, KpiRow, PhaseIntro, SectionTitle } from "../ui";
import { COLORS, deviceName, P3, WithData, type Phase3Data } from "./data";

export function Phase3Uganda() {
  return (
    <>
      <PhaseIntro
        eyebrow="Phase 3 · Étape 2"
        title="Des photos entières aux cellules"
        subtitle="Le modèle lit une cellule à la fois. Il faut donc découper chaque photo, puis prendre les mêmes 78 mesures qu'au NIH."
      />
      <WithData>{(d) => <Content d={d} />}</WithData>
    </>
  );
}

function Content({ d }: { d: Phase3Data }) {
  const c = d.counts;
  const kept = c.parasite_cells_annotated - c.parasite_cells_lost;
  return (
    <>
      <KpiRow>
        <Kpi label="Photos reçues" value={int(c.fields)} badge="Hôpital de Kiruddu" tone="raw" />
        <Kpi label="Photos utilisées" value={int(c.fields_used)} badge={`${int(c.fields - c.fields_used)} écartées`} />
        <Kpi label="Cellules saines" value={int(c.per_class.Uninfected)} badge="Sans annotation de parasite" />
        <Kpi label="Cellules parasitées" value={int(c.per_class.Parasitized)} badge={`${pct(c.per_class.Parasitized / c.cells)} des cellules`} tone="rej" />
      </KpiRow>

      <section className="card">
        <SectionTitle>D'où viennent ces photos ?</SectionTitle>
        <InfoPanel>
          <p><b>Source :</b> Lacuna Malaria Datasets, <a href="https://doi.org/10.7910/DVN/VEADSE" target="_blank" rel="noreferrer">doi.org/10.7910/DVN/VEADSE</a>, licence CC BY 4.0. Photos recadrées et annotées par nos soins sur cette page.</p>
          <p><b>Prises avec :</b> des téléphones posés sur un microscope, surtout un Samsung et un Xiaomi.</p>
          <p><b>Ce qui manque :</b> le numéro de patient ou de lame. On ne sait donc pas combien de patients il y a.</p>
        </InfoPanel>
      </section>

      <section className="card">
        <SectionTitle sub="Deux photos prises au hasard parmi celles qui contiennent 4 à 8 cellules parasitées, une par téléphone.">
          Le découpage en images
        </SectionTitle>
        <Legend items={[{ label: "Cellule parasitée (annotée)", color: "#d0021b" }, { label: "Cellule sans annotation", color: "#2f6fb0" }]} />
        <div className="grid-2 tight">
          {d.fields.map((f) => (
            <figure key={f.file} className="step-figure photo-figure">
              <figcaption className="step-title">{deviceName(f.device)}</figcaption>
              <a href={`${P3}/${f.file}`} target="_blank" rel="noreferrer" aria-label="Ouvrir la photo en grand">
                <img src={`${P3}/${f.file}`} alt={`Photo de frottis découpée : ${f.n_cells} cellules, dont ${f.n_parasitized} parasitées`} />
              </a>
              <p className="muted small">{f.n_cells} cellules gardées, dont {f.n_parasitized} parasitées.</p>
            </figure>
          ))}
        </div>
        <p className="muted small">Les cellules sans cadre sont écartées : coupées par le bord, ou collées à d'autres.</p>
        <p><a href="#p3-essayer">Essayer le découpage sur votre propre photo</a></p>
      </section>

      <section className="card">
        <SectionTitle>Ce que le découpage perd</SectionTitle>
        <WaterfallChart
          colors={{ absolute: COLORS.nih, decrease: "#c2410c", total: "#2f7d4f" }}
          steps={[
            { label: "Cellules parasitées annotées", value: c.parasite_cells_annotated, kind: "absolute", text: int(c.parasite_cells_annotated) },
            { label: "Perdues au découpage", value: -c.parasite_cells_lost, kind: "relative", text: `-${int(c.parasite_cells_lost)}` },
            { label: "Montrées au modèle", value: kept, kind: "total", text: int(kept) },
          ]}
        />
        <Comment>
          {pct(c.parasite_cells_lost / c.parasite_cells_annotated, 0)} des cellules parasitées n'arrivent jamais au
          modèle, surtout parce que des globules sont collés ou empilés. C'est plus que les {int(d.results.externe.fn)}{" "}
          que le modèle manque ensuite : améliorer le découpage est donc une priorité.
        </Comment>
        <Callout tone="info">Ce décompte porte sur les photos utilisées, pas sur les photos écartées.</Callout>
      </section>
    </>
  );
}
