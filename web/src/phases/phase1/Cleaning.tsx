// Phase 1 · Étape 2 : Nettoyage (qualité et filtrage). Reprend app.py, étape 2.
import { Comment } from "../../components/ui";
import { useState } from "react";
import { int } from "../../lib/format";
import { DonutChart, HBarChart, VBarChart, WaterfallChart } from "../charts";
import { Callout, ChartNote, Kpi, KpiRow, PhaseIntro, ProblemCard, SectionTitle } from "../ui";
import { pct2, WithData } from "./common";
import { CLASS_COLORS, P1, totals, type Phase1Data } from "./data";

const GOOD = "#2f7d4f";
const BAD = "#c2410c";
const WARN = "#d99a06";
const NEUTRAL = "#a8a29e";

export function Phase1Cleaning() {
  return (
    <>
      <PhaseIntro
        eyebrow="Phase 1 · Étape 2"
        title="Nettoyage — Contrôle qualité et filtrage des données"
        subtitle={<>Bilan exécutif et indicateurs clés comparant le <b>dataset initial (brut)</b> et le <b>dataset nettoyé</b> sur l'intégralité des 27 560 échantillons.</>}
      />
      <WithData>{(d) => <Content d={d} />}</WithData>
    </>
  );
}

function Content({ d }: { d: Phase1Data }) {
  const t = totals(d);
  const s = d.summary;
  const par = s.parasitized_cleaned ?? 13769;
  const uni = s.uninfected_cleaned ?? 13772;
  const sharpRaw = s.raw_metrics?.mean_sharpness ?? 2279.77;
  const sharpClean = s.cleaned_metrics?.mean_sharpness ?? 2279.9;
  const contRaw = s.raw_metrics?.mean_contrast ?? 0.99993;
  const contClean = s.cleaned_metrics?.mean_contrast ?? 1.0;
  const nf = (x: number, dg: number) => new Intl.NumberFormat("fr-FR", { minimumFractionDigits: dg, maximumFractionDigits: dg }).format(x);

  const [rej, setRej] = useState(d.rejected[0]?.filename ?? "");
  const row = d.rejected.find((r) => r.filename === rej);

  return (
    <>
      <KpiRow>
        <Kpi label="Dataset initial (brut)" value={int(t.raw)} badge="100 % fichiers sources" tone="raw" />
        <Kpi label="Dataset nettoyé (validé)" value={int(t.clean)} badge={`${pct2((t.clean / t.raw) * 100)} retenus conformes`} />
        <Kpi label="Anomalies éliminées" value={t.rejected} badge={`${t.corrupt} non-images + ${t.defective} cadrages défectueux`} tone="rej" />
        <Kpi label="Équilibre parasité / sain" value="49.99% / 50.01%" badge="13 769 parasitées / 13 772 saines" />
      </KpiRow>

      <section className="card">
        <SectionTitle>Entonnoir de filtrage (waterfall)</SectionTitle>
        <WaterfallChart
          colors={{ absolute: "#7a8ca3", decrease: BAD, total: GOOD }}
          steps={[
            { label: "1. Fichiers bruts (data/raw)", value: t.raw, kind: "absolute", text: int(t.raw) },
            { label: "2. Fichiers système (.db)", value: -t.corrupt, kind: "relative", text: `-${t.corrupt}` },
            { label: "3. Cadrages défectueux", value: -t.defective, kind: "relative", text: `-${t.defective}` },
            { label: "4. Dataset nettoyé (data/cleaned)", value: t.clean, kind: "total", text: int(t.clean) },
          ]}
        />
        <Comment label="Lecture">
          On part des {int(t.raw)} fichiers bruts ; chaque marche rouge retire une catégorie d'anomalie
          ({t.corrupt} fichiers système, {t.defective} cellules mal cadrées). La barre verte est le
          dataset conservé : {int(t.clean)} images, soit presque tout. Le nettoyage enlève le bruit sans
          appauvrir les données.
        </Comment>
      </section>

      <section className="card">
        <SectionTitle sub="Représentations graphiques épurées par diagrammes en bâtons et diagramme circulaire avec légendes détaillées.">
          Comparatif visuel direct des indicateurs clés
        </SectionTitle>
        <div className="chart-grid">
          <div className="chart-block">
            <h3>1. Typologie et sort des 27 560 fichiers sources</h3>
            <HBarChart
              xMax={31000}
              xLabel="Nombre de fichiers"
              items={[
                { label: "Fichiers système (.db)", value: t.corrupt, color: WARN, text: `${t.corrupt} fichiers écartés (${nf((t.corrupt / t.raw) * 100, 3)} %)` },
                { label: "Cadrages défectueux", value: t.defective, color: BAD, text: `${t.defective} images écartées (${nf((t.defective / t.raw) * 100, 2)} %)` },
                { label: "Images conformes", value: t.clean, color: GOOD, text: `${int(t.clean)} images retenues (${nf((t.clean / t.raw) * 100, 2)} %)` },
              ]}
            />
            <ChartNote>27 541 images conformes validées (99,93 %) et 19 fichiers anormaux isolés ({t.corrupt} fichiers Windows Thumbs.db + {t.defective} globules tronqués).</ChartNote>
          </div>
          <div className="chart-block">
            <h3>2. Équilibre biologique des classes (dataset nettoyé)</h3>
            <DonutChart
              center="1:1"
              centerSub="parité"
              slices={[
                { label: `Cellules parasitées (${int(par)} images — 49,99 %)`, value: par, color: CLASS_COLORS.Parasitized },
                { label: `Cellules non infectées / saines (${int(uni)} images — 50,01 %)`, value: uni, color: CLASS_COLORS.Uninfected },
              ]}
            />
            <ChartNote>Parité stricte rigoureusement préservée (13 769 parasitées vs 13 772 saines, soit 49,99 % vs 50,01 %, écart de 3 images seulement).</ChartNote>
          </div>
          <div className="chart-block">
            <h3>3. Éradication des cadrages défectueux (&gt; 60% de fond noir)</h3>
            <VBarChart
              yDomain={[0, 22]}
              yLabel="Nombre de cellules anormales"
              items={[
                { label: "Dataset initial (brut)", value: t.defective, color: BAD, text: `${t.defective} cellules critiques (max 70,0 % noir)` },
                { label: "Dataset nettoyé", value: 0, color: GOOD, text: "0 cellule critique (max 59,7 % noir)" },
              ]}
            />
            <ChartNote>Élimination des 17 cellules rejetées en périphérie du crop (-100 % d'anomalies de cadrage), garantissant que chaque image conserve une hématie exploitable.</ChartNote>
          </div>
          <div className="chart-block">
            <h3>4. Stabilisation des métriques physiques (netteté et contraste)</h3>
            <div className="grid-2 tight">
              <VBarChart
                title="Netteté moyenne (Laplacien)"
                yDomain={[2270, 2285]}
                textInside
                items={[
                  { label: "Brut", value: sharpRaw, color: NEUTRAL, text: nf(sharpRaw, 2) },
                  { label: "Nettoyé", value: sharpClean, color: GOOD, text: nf(sharpClean, 2) },
                ]}
              />
              <VBarChart
                title="Contraste moyen (Michelson)"
                yDomain={[0.9998, 1.0001]}
                textInside
                items={[
                  { label: "Brut", value: contRaw, color: NEUTRAL, text: nf(contRaw, 5) },
                  { label: "Nettoyé", value: contClean, color: GOOD, text: nf(contClean, 5) },
                ]}
              />
            </div>
            <ChartNote>Suppression des fichiers sans gradients et conservation intégrale de la dynamique du signal biologique.</ChartNote>
          </div>
        </div>
      </section>

      <section className="card">
        <SectionTitle>Problèmes identifiés et solutions appliquées</SectionTitle>
        <div className="chart-grid">
          <ProblemCard
            title="1. Cadrages défectueux et cellules tronquées"
            meta="17 fichiers sur 27 560 (0,06 %) — seuil de coupure : noir > 60 %"
            constat="17 hématies ont été découpées en périphérie de lame microscopique, laissant entre 60,1 % et 70,0 % de l'image en fond noir artificiel vide."
            risque="Biais d'apprentissage qui forcerait les modèles à classifier du vide plutôt qu'une hématie (risque accru de faux négatifs)."
            solution={<>Règle de coupure automatique sur la sous-exposition extrême (<code>pct_underexposed &gt; 60 %</code>). Ces 17 images sont isolées ; le dataset nettoyé est strictement borné à 59,7 % de fond noir.</>}
          />
          <ProblemCard
            title="3. Biais du fond noir artificiel sur l'analyse colorimétrique"
            meta="27 541 images concernées — masquage spatial HSV"
            constat="Les cellules NIH sont détourées sur un fond noir pur. Ce fond gonfle artificiellement le contraste global de Michelson à 1,0, masquant les variations internes de l'hématie."
            risque="Altération des descripteurs de texture et de coloration Giemsa si les pixels noirs du fond sont intégrés aux calculs statistiques."
            solution={<>Masquage automatique préalable dans l'espace HSV (<code>Value &gt; 0.15</code>) pour restreindre l'extraction des descripteurs exclusivement au cytoplasme cellulaire.</>}
          />
          <ProblemCard
            title="2. Fichiers système résiduels Windows"
            meta="2 fichiers sur 27 560 (0,01 %) — format binaire Thumbs.db"
            constat={<>Deux bases de données de miniatures Windows (<code>Thumbs.db</code>, 9,4 Mo et 9,5 Mo) étaient présentes dans les dossiers sources Kaggle (1 dans <code>Parasitized</code>, 1 dans <code>Uninfected</code>).</>}
            risque="Crash des chargeurs d'images matriciels (OpenCV, PIL), erreurs de décodage et interruption des générateurs de lots d'entraînement."
            solution={<>Contrôle strict des extensions d'image (<code>.png</code>, <code>.jpg</code>) et vérification du décodage matriciel. Les deux fichiers ont été automatiquement isolés dès l'ingestion.</>}
          />
          <ProblemCard
            title="4. Traçabilité et préservation non destructive"
            meta="100 % des originaux intacts — traçabilité d'audit"
            constat="Modifier ou écraser les fichiers bruts détruit l'historique d'audit médical et empêche la vérification indépendante des résultats."
            risque="Perte de reproductibilité scientifique et non-conformité aux standards d'audit des données médicales."
            solution={<>Le dossier source <code>Phase_1/data/raw/</code> est maintenu strictement intact en lecture seule. Les 27 541 images nettoyées sont organisées de manière isolée dans <code>Phase_1/data/cleaned/</code>.</>}
          />
        </div>
      </section>

      <section className="card">
        <SectionTitle>Galerie des 19 fichiers rejetés</SectionTitle>
        {row && (
          <div className="chart-grid">
            <div className="stack">
              <label className="field">
                <span>Sélectionner une cellule anormale pour inspection :</span>
                <select value={rej} onChange={(e) => setRej(e.target.value)}>
                  {d.rejected.map((r) => <option key={r.filename} value={r.filename}>{r.filename}</option>)}
                </select>
              </label>
              <p><b>Nom du fichier :</b> <code>{row.filename}</code></p>
              <p><b>Motif du rejet :</b> <span className="badge badge-rej">{row.quality_notes}</span></p>
              <ul className="plain-list">
                <li><b>Pourcentage de fond noir :</b> <code>{pct2(row.pct_underexposed)}</code> (Seuil max : 60,0 %)</li>
                <li><b>Dimensions :</b> <code>{row.width} x {row.height} pixels</code></li>
                <li><b>Classe biologique d'origine :</b> <code>{row.category}</code></li>
              </ul>
              <Callout tone="info">Diagnostic visuel : L'hématie a été tronquée sur le coin du cadre lors de l'extraction, laissant une dominante de fond noir vide qui fausserait l'entraînement d'un modèle.</Callout>
            </div>
            <figure className="step-figure" style={{ maxWidth: 260 }}>
              <img src={`${P1}/rejected/${row.filename}`} alt={`Cellule rejetée : ${row.filename}`} />
              <p className="muted small">Cellule rejetée : {row.filename}</p>
            </figure>
          </div>
        )}
      </section>
    </>
  );
}
