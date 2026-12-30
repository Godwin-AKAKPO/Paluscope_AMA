// Phase 1 · Étape 3 : Normalisation couleur (transfert de Reinhard). Reprend app.py, étape 3.
import { Comment } from "../../components/ui";
import { useState } from "react";
import { HistogramChart, Legend } from "../charts";
import { InfoPanel, PhaseIntro, SectionTitle } from "../ui";
import { WithData } from "./common";
import { P1, type Phase1Data } from "./data";

const EDGES = Array.from({ length: 33 }, (_, i) => i * 8);
const CHANNELS = [
  { name: "Canal rouge", color: "#dc2626" },
  { name: "Canal vert", color: "#16a34a" },
  { name: "Canal bleu", color: "#2563eb" },
];

export function Phase1Normalization() {
  return (
    <>
      <PhaseIntro
        eyebrow="Phase 1 · Étape 3"
        title="Normalisation couleur — Transfert de Reinhard"
        subtitle="Harmonisation des distributions colorimétriques dans l'espace CIE L*a*b* pour compenser la variabilité Giemsa."
      />
      <section className="card">
        <InfoPanel>
          <p><b>Objectif méthodologique :</b> Les frottis sanguins présentent des variations d'intensité et de teinte liées aux lots de coloration Giemsa (rapport éosine / bleu de méthylène), au pH du tampon et aux capteurs optiques.</p>
          <p><b>Algorithme de Reinhard et al. (2001) :</b> Conversion dans l'espace perceptuel décorrélé <b>CIE L*a*b*</b>, puis alignement des moyennes et écarts-types de chaque canal sur un profil étalon de référence :</p>
          <code>L*<sub>norm</sub> = (L*<sub>src</sub> - μ<sub>src</sub>) × (σ<sub>target</sub> / σ<sub>src</sub>) + μ<sub>target</sub></code>
        </InfoPanel>
      </section>
      <WithData>{(d) => <Demo d={d} />}</WithData>
    </>
  );
}

function Demo({ d }: { d: Phase1Data }) {
  const [name, setName] = useState(d.normalization[0]?.name ?? "");
  const item = d.normalization.find((n) => n.name === name);
  if (!item) return null;
  return (
    <section className="card">
      <SectionTitle>Démonstrateur interactif de normalisation</SectionTitle>
      <label className="field">
        <span>Sélectionner une image nettoyée pour tester la normalisation :</span>
        <select value={name} onChange={(e) => setName(e.target.value)}>
          {d.normalization.map((n) => <option key={n.name}>{n.name}</option>)}
        </select>
      </label>
      <div className="pair-grid">
        <figure className="step-figure" style={{ maxWidth: 260 }}>
          <figcaption className="step-title"><b>Image avant normalisation (RGB brut)</b></figcaption>
          <img key={name} src={`${P1}/samples/${name}`} alt="Image originale" />
          <p className="muted small">Originale : {name}</p>
        </figure>
        <figure className="step-figure" style={{ maxWidth: 260 }}>
          <figcaption className="step-title"><b>Image après normalisation (Reinhard CIE L*a*b*)</b></figcaption>
          <img key={name} src={`${P1}/normalized/${name}`} alt="Image normalisée" />
          <p className="muted small">Normalisée sur le profil Giemsa étalon</p>
        </figure>
      </div>
      <p className="step-title"><b>Comparaison des distributions d'intensité par canal (RGB vs Normalisé)</b></p>
      <Legend items={CHANNELS.map((c) => ({ label: c.name, color: c.color }))} />
      <div className="grid-2 tight">
        <HistogramChart title="Canaux RGB d'origine" edges={EDGES}
                        series={CHANNELS.map((c, i) => ({ name: c.name, counts: item.hist.orig[i], color: c.color, opacity: 0.5 }))} />
        <HistogramChart title="Canaux RGB normalisés" edges={EDGES}
                        series={CHANNELS.map((c, i) => ({ name: c.name, counts: item.hist.norm[i], color: c.color, opacity: 0.5 }))} />
      </div>
      <Comment>
        À gauche, les couleurs telles que l'appareil les a capturées ; à droite, après normalisation.
        Les trois canaux sont recalés sur un même profil de coloration Giemsa : deux lames colorées un
        peu différemment deviennent comparables, et le modèle apprend la forme du parasite plutôt que
        la teinte d'un laboratoire.
      </Comment>
    </section>
  );
}
