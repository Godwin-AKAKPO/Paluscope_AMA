// Phase 1 · Étape 4 : Patches et candidats (segmentation). Reprend app.py, étape 4.
import { useState } from "react";
import { Callout, InfoPanel, PhaseIntro, SectionTitle } from "../ui";
import { DataTable, WithData } from "./common";
import { P1, type Phase1Data } from "./data";

const COLS = ["candidate_id", "x", "y", "width", "height", "area", "circularity", "aspect_ratio"];

export function Phase1Candidates() {
  return (
    <>
      <PhaseIntro
        eyebrow="Phase 1 · Étape 4"
        title="Patches et candidats — Découpage et détection d'inclusions"
        subtitle="Segmentation des zones d'intérêt intracellulaires Giemsa pour isoler les anneaux et trophozoïtes de Plasmodium."
      />
      <section className="card">
        <InfoPanel>
          <p><b>Principe de segmentation candidate :</b> Détection classique sans apprentissage profond combinant l'espace <b>HSV</b> et des opérations morphologiques :</p>
          <p>- <b>Exclusion du fond noir :</b> Seuil sur la luminance (<code>Value &gt; 0.15</code>) pour restreindre l'analyse à l'érythrocyte.</p>
          <p>- <b>Isolation de la chromatine parasitaire :</b> Détection des teintes magenta / violacées caractéristiques de la coloration nucléaire de Giemsa (<code>Hue ∈ [0.65, 0.95]</code>).</p>
          <p>- <b>Filtrage morphologique :</b> Fermeture géodésique et rejet des artéfacts d'aire aberrante.</p>
          <p><i>Avertissement déontologique :</i> Les régions détectées représentent des zones d'intérêt visuel et non un diagnostic biologique affirmé.</p>
        </InfoPanel>
      </section>
      <WithData>{(d) => <Viewer d={d} />}</WithData>
    </>
  );
}

function Viewer({ d }: { d: Phase1Data }) {
  const [name, setName] = useState(d.candidates[0]?.name ?? "");
  const item = d.candidates.find((c) => c.name === name);
  if (!item) return null;
  return (
    <section className="card">
      <SectionTitle>Visualiseur interactif de segmentation de régions candidates</SectionTitle>
      <label className="field">
        <span>Sélectionner une hématie parasitée :</span>
        <select value={name} onChange={(e) => setName(e.target.value)}>
          {d.candidates.map((c) => <option key={c.name}>{c.name}</option>)}
        </select>
      </label>
      <div className="step-grid cols-3 narrow">
        <figure className="step-figure">
          <figcaption className="step-title"><b>1. Cellule originale</b></figcaption>
          <img key={name} src={`${P1}/samples/${name}`} alt="Cellule originale" />
          <p className="muted small">{name}</p>
        </figure>
        <figure className="step-figure">
          <figcaption className="step-title"><b>2. Masque d'inclusions (HSV)</b></figcaption>
          <img key={name} src={`${P1}/mask/${name}`} alt="Masque binaire" />
          <p className="muted small">Masque binaire des taches Giemsa</p>
        </figure>
        <figure className="step-figure">
          <figcaption className="step-title"><b>3. Boîtes candidates détectées</b></figcaption>
          <img key={name} src={`${P1}/annotated/${name}`} alt="Boîtes candidates" />
          <p className="muted small">{item.rows.length} inclusion(s) candidate(s)</p>
        </figure>
      </div>
      <p className="step-title"><b>Tableau des descripteurs géométriques des régions candidates</b></p>
      {item.rows.length ? (
        <DataTable columns={COLS} rows={item.rows} />
      ) : (
        <Callout tone="info">Aucune inclusion candidate d'aire supérieure à 12 pixels détectée sur cet échantillon.</Callout>
      )}
    </section>
  );
}
