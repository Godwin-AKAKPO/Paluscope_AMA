// Page « Résultats » : comparaison des 6 modèles de la Phase 2.
//
// Toutes les données viennent de l'API : GET /models puis GET /models/{id} pour
// chaque modèle. Rien n'est écrit en dur : après un nouvel entraînement
// (`make train` puis POST /models/reload), la page affiche les nouveaux chiffres.
//
// Un seul sélecteur « Test / Validation » en haut pilote tous les graphiques.
import { useState } from "react";
import { useModelCards } from "../api/hooks";
import { AucConsistency } from "../components/AucConsistency";
import { ConfusionMatrices } from "../components/ConfusionMatrices";
import { CriteriaStrips, type Partition } from "../components/CriteriaStrips";
import { Importances } from "../components/Importances";
import { ResultsTable } from "../components/ResultsTable";
import { RocChart } from "../components/RocChart";
import { Card, Loading, Segmented } from "../components/ui";
import { fmt, int, pct } from "../lib/format";

const PARTITIONS: { value: Partition; label: string }[] = [
  { value: "test", label: "Test" },
  { value: "val", label: "Validation" },
];

export function ResultsPage() {
  const { list, cards, isLoading, error } = useModelCards();
  const [partition, setPartition] = useState<Partition>("test");

  if (!cards || !list) return <Loading error={error} isLoading={isLoading} />;

  const championId = list.champion_model_id ?? "";
  const champion = cards.find((c) => c.model_id === championId) ?? cards[0];
  const ev = champion.evaluation[partition];
  const partitionText =
    partition === "test"
      ? `Test : ${ev.n_patients} patients jamais vus, ${int(ev.n_cells)} cellules (${pct(ev.positive_rate)} parasitées).`
      : `Validation : ${ev.n_patients} patients, ${int(ev.n_cells)} cellules (${pct(ev.positive_rate)} parasitées). Sert à fixer le seuil et à choisir le champion.`;

  const selector = (
    <Segmented label="Partition" value={partition} onChange={setPartition} options={PARTITIONS} />
  );

  return (
    <>
      <div className="page-intro">
        <h1>Résultats des 6 modèles</h1>
        <p className="muted">
          Classification cellule parasitée / saine sur NIH Malaria, à partir de{" "}
          {champion.feature_names.length} features explicites. Champion :{" "}
          <strong>{champion.display_name}</strong> (ROC-AUC de validation{" "}
          {fmt(champion.evaluation.val.metrics.roc_auc)}).
        </p>
        <div className="controls">
          {selector}
          <span className="muted small">{partitionText}</span>
        </div>
      </div>

      <Card
        title="Les critères du cahier des charges"
        subtitle="Un point par modèle. Attention : l'axe commence à 0,90 pour rendre les écarts visibles. Survoler une ligne pour voir le calcul."
      >
        <CriteriaStrips cards={cards} partition={partition} championId={championId} />
      </Card>

      <Card
        title="Matrices de confusion"
        subtitle="Ce que le modèle a décidé, comparé à la réalité. Survoler une case pour sa signification."
      >
        <ConfusionMatrices cards={cards} partition={partition} championId={championId} />
      </Card>

      <div className="grid-2">
        <Card
          title="Courbes ROC"
          subtitle="Sensibilité obtenue pour chaque taux de faux positifs, tous seuils confondus."
        >
          <RocChart cards={cards} partition={partition} championId={championId} />
        </Card>
        <Card
          title="Ce qui pèse dans la décision"
          subtitle="Importance native des features (modèles qui en ont une)."
        >
          <Importances cards={cards} />
        </Card>
      </div>

      <Card
        title="Stabilité du ROC-AUC : CV, validation, test"
        subtitle="Des valeurs proches aux trois étapes indiquent qu'il n'y a ni sur-apprentissage ni fuite. L'axe commence à 0,97."
      >
        <AucConsistency cards={cards} championId={championId} />
      </Card>

      <Card title="Tous les chiffres" subtitle={`Partition : ${partition === "test" ? "test" : "validation"}.`}>
        <ResultsTable cards={cards} partition={partition} championId={championId} />
      </Card>
    </>
  );
}
