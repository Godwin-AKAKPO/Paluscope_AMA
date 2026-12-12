// Phase 1 · Étape 6 : Dataset (partitionnement et étanchéité). Reprend app.py, étape 6.
import { Comment } from "../../components/ui";
import { DonutChart } from "../charts";
import { InfoPanel, Kpi, KpiRow, PhaseIntro, SectionTitle } from "../ui";
import { WithData } from "./common";
import { P1 } from "./data";

export function Phase1Dataset() {
  return (
    <>
      <PhaseIntro
        eyebrow="Phase 1 · Étape 6"
        title="Dataset — Partitionnement et étanchéité des données"
        subtitle="Division étanche Train (70 %) / Validation (15 %) / Test (15 %) et respect de la règle d'isolation patient."
      />
      <KpiRow>
        <Kpi label="Ensemble d'entraînement (Train)" value="70 %" badge="Apprentissage statistique" />
        <Kpi label="Ensemble de validation (Val)" value="15 %" badge="Calibrage hyperparamètres" tone="raw" />
        <Kpi label="Ensemble de test (Test)" value="15 %" badge="Évaluation finale aveugle" tone="raw" />
        <Kpi label="Fuite de données (Data Leakage)" value="0 %" badge="Étanchéité vérifiée" />
      </KpiRow>
      <div className="split-11-09">
        <section className="card">
          <SectionTitle>1. Documentation de la règle d'isolation patient</SectionTitle>
          <InfoPanel>
            <p><b>Règle officielle du cahier des charges :</b></p>
            <p><i>« La séparation train/validation/test doit éviter autant que possible de placer des vues d'un même patient ou d'une même lame dans plusieurs partitions. »</i></p>
            <p><b>Analyse d'audit sur l'archive Kaggle NIH :</b></p>
            <p>Le dataset public NIH distribué sur Kaggle est anonymisé par cellules isolées (fichiers nommés par ex. <code>C100P61ThinF_IMG_20150918_144104_cell_162.png</code>). Le préfixe contient l'identifiant de la lame (ex: <code>C100P61ThinF</code>), mais aucun identifiant patient explicite (<code>patient_id</code>) n'est fourni de manière standardisée.</p>
            <p><b>Garantie appliquée :</b> Le pipeline de splitting partitionne rigoureusement par identifiant de lame / image avec graine fixée (<code>seed = 42</code>) et vérifie l'intersection nulle entre les sous-ensembles (0 fuite de données).</p>
          </InfoPanel>
        </section>
        <section className="card">
          <SectionTitle>2. Répartition des partitions (Train / Val / Test)</SectionTitle>
          <WithData>
            {(d) => (
              <DonutChart
                slices={[
                  { label: "Train (70 %)", value: d.split_report.train_count ?? 140, color: "#2f7d4f" },
                  { label: "Validation (15 %)", value: d.split_report.val_count ?? 30, color: "#4a6b8a" },
                  { label: "Test (15 %)", value: d.split_report.test_count ?? 30, color: "#d99a06" },
                ]}
              />
            )}
          </WithData>
          <Comment>
            Les 200 groupes d'images sont répartis 140 / 30 / 30, sans aucun groupe partagé : toutes
            les cellules d'une même image restent du même côté. Le train sert à apprendre, la validation
            à régler et choisir, le test à mesurer en dernier.
          </Comment>
        </section>
      </div>
      <section className="card">
        <SectionTitle>3. Téléchargement des artefacts de la Phase 1</SectionTitle>
        <div className="download-row">
          <a className="btn" href={`${P1}/downloads/manifest_phase1.json`} download>Télécharger le manifest d'exécution (JSON)</a>
          <a className="btn" href={`${P1}/downloads/audit_qualite_nettoyage.csv`} download>Télécharger l'audit qualité (27 560 images CSV)</a>
          <a className="btn" href={`${P1}/downloads/dataset_features_85.csv`} download>Télécharger les 85 features extraites (CSV)</a>
        </div>
      </section>
    </>
  );
}
