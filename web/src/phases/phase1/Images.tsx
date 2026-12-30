// Phase 1 · Étape 1 : Images (ingestion et inventaire). Reprend app.py, étape 1.
import { Comment } from "../../components/ui";
import { useState } from "react";
import { int } from "../../lib/format";
import { Legend, ScatterChart } from "../charts";
import { Callout, InfoPanel, Kpi, KpiRow, PhaseIntro, SectionTitle } from "../ui";
import { WithData } from "./common";
import { CLASS_COLORS, P1, totals, type Phase1Data } from "./data";

export function Phase1Images() {
  return (
    <>
      <PhaseIntro
        eyebrow="Phase 1 · Étape 1"
        title="Images — Ingestion et inventaire des données"
        subtitle="Documentation de la provenance, des protocoles d'acquisition et intégrité initiale des 27 560 fichiers sources."
      />
      <WithData>{(d) => <Content d={d} />}</WithData>
    </>
  );
}

function Content({ d }: { d: Phase1Data }) {
  const t = totals(d);
  const pairs = d.duplicates.pairs;
  const intra = pairs.filter((p) => p.category_a === p.category_b).length;
  const inter = pairs.length - intra;
  const [chosen, setChosen] = useState(0);
  const pair = pairs[chosen];

  return (
    <>
      <KpiRow>
        <Kpi label="Fichiers bruts ingérés" value={int(t.raw)} badge="Archive NIH Kaggle" tone="raw" />
        <Kpi label="Classes biologiques" value="2" badge="13 780 parasitées / 13 780 saines" />
        <Kpi label="Doublons stricts (SHA-256)" value="0" badge="100 % d'empreintes uniques" />
        <Kpi label="Format d'acquisition" value="PNG / RGB" badge="8-bit par canal" />
      </KpiRow>

      <div className="split-11-09">
        <section className="card">
          <SectionTitle>1. Fiche de provenance et spécifications cliniques</SectionTitle>
          <InfoPanel>
            <p><b>Organisme source :</b> National Library of Medicine (NLM), National Institutes of Health (NIH), Bethesda, MD, USA.</p>
            <p><b>Site clinique de collecte :</b> Chittagong Medical College Hospital, Bangladesh (cohorte de 150 patients infectés par <i>Plasmodium falciparum</i> et 50 donneurs sains).</p>
            <p><b>Dispositif d'acquisition :</b> Smartphone fixé sur l'oculaire d'un microscope optique conventionnel de routine (objectif 100x à immersion d'huile).</p>
            <p><b>Préparation biologique :</b> Frottis sanguin mince standard (<i>thin blood smear</i>) fixé au méthanol et coloré au réactif de Giemsa.</p>
            <p><b>Résolution et géométrie :</b> Recadrages individuels centrés sur hématies, de 40x40 à 385x394 pixels (médiane : 130x130 pixels).</p>
            <p><b>Étiquetage de référence :</b> Classification binaire experte (Parasitized vs Uninfected) validée par microscopistes de référence du Mahidol-Oxford Research Unit.</p>
          </InfoPanel>
        </section>
        <section className="card">
          <SectionTitle>2. Distribution des dimensions des images</SectionTitle>
          <Legend items={[{ label: "Parasitized", color: CLASS_COLORS.Parasitized }, { label: "Uninfected", color: CLASS_COLORS.Uninfected }]} />
          <ScatterChart points={d.dims} colors={[CLASS_COLORS.Uninfected, CLASS_COLORS.Parasitized]} xLabel="Largeur (pixels)" yLabel="Hauteur (pixels)" />
          <p className="muted small">Nuage de dispersion de la taille des cellules (échantillon représentatif de 2 000 hématies).</p>
          <Comment>
            Les images n'ont pas toutes la même taille (de 40×40 à 385×394 pixels, médiane 130×130) et
            les deux classes se superposent : la taille de l'image ne trahit pas l'étiquette. Il faudra
            quand même ramener toutes les cellules à une taille commune avant de les comparer.
          </Comment>
        </section>
      </div>

      <section className="card">
        <SectionTitle>3. Détection avancée des doublons (SHA-256, pHash DCT, Hamming et MAD)</SectionTitle>
        <p>
          Un audit rigoureux a été conduit sur l'ensemble des 27 541 cellules nettoyées afin de vérifier l'absence
          de doublons exacts et de caractériser les quasi-doublons perceptuels.
        </p>
        <KpiRow>
          <Kpi label="SHA-256 fichiers (binaire)" value={d.duplicates.exact_file_duplicate_groups} badge="0 doublon binaire" />
          <Kpi label="SHA-256 pixels (décodé)" value={d.duplicates.exact_pixel_duplicate_groups} badge="0 doublon visuel strict" />
          <Kpi label="Quasi-doublons perceptuels" value={pairs.length} badge="Hamming ≤ 2 et MAD ≤ 12.0" tone="raw" />
          <Kpi label="Typologie des paires" value={`${intra} / ${inter}`} badge={`${intra} intra-classe / ${inter} inter-classes`} />
        </KpiRow>

        <h3>Protocole de détection en 5 niveaux</h3>
        <div className="table-wrap">
          <table className="text-table">
            <thead><tr><th>Niveau</th><th>Méthode</th><th>Rôle et fonctionnement</th><th>Seuil d'acceptation</th></tr></thead>
            <tbody>
              <tr><td><b>1</b></td><td><b>SHA-256 fichier</b></td><td>Intégrité binaire exacte sur disque</td><td>Hash identique</td></tr>
              <tr><td><b>2</b></td><td><b>SHA-256 pixels</b></td><td>Identité stricte de la matrice RGB décodée</td><td>Hash identique</td></tr>
              <tr><td><b>3</b></td><td><b>pHash + DCT</b></td><td>Empreinte perceptuelle 64 bits basée sur les coefficients 8x8 DCT</td><td>64 bits binaires</td></tr>
              <tr><td><b>4</b></td><td><b>Distance de Hamming</b></td><td>Nombre de bits différents entre empreintes pHash</td><td>≤ 2 bits</td></tr>
              <tr><td><b>5</b></td><td><b>Confirmation MAD</b></td><td>Différence absolue moyenne sur miniatures 32 × 32 pixels</td><td>MAD ≤ 12.0</td></tr>
              <tr><td><b>Opt.</b></td><td><b>Multi-Index Hashing</b></td><td>Découpage en 4 blocs de 16 bits (647 160 paires explorées au lieu de 379 millions O(N²))</td><td>Temps : 30 s</td></tr>
            </tbody>
          </table>
        </div>

        {pair && (
          <>
            <h3>Visualisation comparative des paires de quasi-doublons</h3>
            <p className="muted small">Sélectionnez une paire détectée pour inspecter les deux cellules côte à côte :</p>
            <label className="field">
              <span>Paire à inspecter :</span>
              <select value={chosen} onChange={(e) => setChosen(Number(e.target.value))}>
                {pairs.map((p, i) => (
                  <option key={i} value={i}>
                    {`Paire #${i + 1} : ${p.category_a} (${p.image_a.slice(0, 24)}...) vs ${p.category_b} (${p.image_b.slice(0, 24)}...) — Hamming=${p.hamming_distance}, MAD=${p.mad}`}
                  </option>
                ))}
              </select>
            </label>
            <div className="pair-grid">
              {(["a", "b"] as const).map((s) => (
                <div key={s} className="pair-item">
                  <p><b>Image {s.toUpperCase()} :</b> <code>{pair[`image_${s}`]}</code></p>
                  <p>Classe : <b>{pair[`category_${s}`]}</b></p>
                  <img key={pair[`image_${s}`]} src={`${P1}/duplicates/${pair[`category_${s}`]}/${pair[`image_${s}`]}`} alt={`Image ${s.toUpperCase()}`} width={180} />
                </div>
              ))}
            </div>
            {pair.category_a !== pair.category_b ? (
              <Callout tone="warning">
                Attention : cette paire est inter-classes (une cellule est étiquetée Parasitized et l'autre Uninfected).
                Leur très forte similarité visuelle (pHash + MAD) signale un potentiel bruit d'étiquetage ou une inclusion équivoque.
              </Callout>
            ) : (
              <Callout tone="success">
                Paire intra-classe cohérente ({pair.category_a}). Distance de Hamming : {pair.hamming_distance}, MAD : {pair.mad}.
              </Callout>
            )}
          </>
        )}
      </section>
    </>
  );
}
