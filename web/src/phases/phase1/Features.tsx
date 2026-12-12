// Phase 1 · Étape 5 : Features (extraction des descripteurs). Reprend app.py, étape 5.
import { useState } from "react";
import { Comment, Loading } from "../../components/ui";
import { int } from "../../lib/format";
import { ScatterContinuous } from "../charts";
import { Callout, Kpi, KpiRow, PhaseIntro, SectionTitle } from "../ui";
import { DataTable } from "./common";
import { usePhase1Features, type Phase1Features } from "./data";

export function Phase1Features() {
  const q = usePhase1Features();
  return (
    <>
      <PhaseIntro
        eyebrow="Phase 1 · Étape 5"
        title="Features — Extraction des 85 descripteurs tabulaires"
        subtitle="Ingénierie des caractéristiques morphologiques, colorimétriques, texture GLCM/LBP et gradients HOG."
      />
      <KpiRow>
        <Kpi label="Morphologie & géométrie" value="8" badge="Aire, circularité, compacité" />
        <Kpi label="Colorimétrie multicanaux" value="36" badge="RGB, HSV, CIE L*a*b*" />
        <Kpi label="Texture GLCM & LBP" value="34" badge="Contraste, homogénéité, micro-motifs" />
        <Kpi label="Gradients & HOG" value="7" badge="Histogramme de gradients orientés" />
      </KpiRow>
      <section className="card">
        <SectionTitle>Explorateur interactif du jeu de features extrait</SectionTitle>
        {q.data ? (
          <Explorer f={q.data} />
        ) : q.isError ? (
          <Callout tone="info">Aucun fichier de features trouvé dans <code>outputs/features/</code>. Lancez le pipeline pour générer les descripteurs.</Callout>
        ) : (
          <Loading error={null} isLoading />
        )}
      </section>
    </>
  );
}

function Explorer({ f }: { f: Phase1Features }) {
  const cols = f.feature_cols;
  const [xf, setX] = useState(cols[Math.min(2, cols.length - 1)]);
  const [yf, setY] = useState(cols[Math.min(15, cols.length - 1)]);
  return (
    <>
      <p className="muted small">Dataset de features : {int(f.n_rows)} lignes de patches/candidats × {f.n_cols} colonnes.</p>
      <div className="grid-2 tight">
        <label className="field">
          <span>Sélectionner la caractéristique en abscisse (X) :</span>
          <select value={xf} onChange={(e) => setX(e.target.value)}>{cols.map((c) => <option key={c}>{c}</option>)}</select>
        </label>
        <label className="field">
          <span>Sélectionner la caractéristique en ordonnée (Y) :</span>
          <select value={yf} onChange={(e) => setY(e.target.value)}>{cols.map((c) => <option key={c}>{c}</option>)}</select>
        </label>
      </div>
      <ScatterContinuous
        x={f.values[xf] as number[]}
        y={f.values[yf] as number[]}
        c={f.foreground_ratio}
        xLabel={xf}
        yLabel={yf}
        cLabel="Taux cellule utile"
      />
      <Comment label="Lecture">
        Chaque point est une cellule, placée selon les deux mesures choisies dans les menus. Si deux
        groupes de points se séparent nettement, ces deux mesures aident à distinguer les cellules ;
        s'ils se mélangent, elles apportent peu. Changez les axes pour explorer les 74 mesures.
      </Comment>
      <p className="step-title"><b>Aperçu des premières lignes du fichier de features (Parquet/CSV)</b></p>
      <DataTable columns={f.head_cols} rows={f.head} />
    </>
  );
}
