// Page « Résultats » : comparaison des 6 modèles de la Phase 2.
//
// Toutes les données viennent de l'API : GET /models puis GET /models/{id} pour
// chaque modèle. Rien n'est écrit en dur : après un nouvel entraînement
// (`make train` puis POST /models/reload), la page affiche les nouveaux chiffres,
// y compris dans les commentaires sous les graphiques.
//
// La page suit l'ordre réel du protocole :
//   1. entraînement (140 patients) → 2. validation : seuil + choix du champion
//   → 3. test, en dernier, pour mesurer sans rien décider.
import { useState } from "react";
import { useModelCards } from "../api/hooks";
import type { ModelCard } from "../api/client";
import { AucConsistency } from "../components/AucConsistency";
import { ConfusionMatrices } from "../components/ConfusionMatrices";
import { CriteriaStrips, type Partition } from "../components/CriteriaStrips";
import { Importances } from "../components/Importances";
import { ResultsTable } from "../components/ResultsTable";
import { RocChart } from "../components/RocChart";
import { SensSpecBars } from "../components/SensSpecBars";
import { Card, Comment, Loading, Segmented } from "../components/ui";
import { fmt, int, pct } from "../lib/format";

// Ordre chronologique : la validation sert à décider, le test vient en dernier.
const PARTITIONS: { value: Partition; label: string }[] = [
  { value: "val", label: "Validation (choix)" },
  { value: "test", label: "Test (mesure finale)" },
];

const fr = (x: number, d = 3) => fmt(x, d);

/** Le modèle qui a la plus petite / la plus grande valeur d'une métrique. */
function extremes(cards: ModelCard[], get: (c: ModelCard) => number) {
  const sorted = [...cards].sort((a, b) => get(a) - get(b));
  return { lo: sorted[0], hi: sorted[sorted.length - 1] };
}

/** Encadré « Comment le meilleur modèle a été choisi ». */
function ChampionChoice({ cards, champion }: { cards: ModelCard[]; champion: ModelCard }) {
  const ranked = [...cards].sort((a, b) => b.evaluation.val.metrics.roc_auc - a.evaluation.val.metrics.roc_auc);
  const best = ranked[0].evaluation.val.metrics.roc_auc;
  const worst = ranked[ranked.length - 1].evaluation.val.metrics.roc_auc;
  const second = ranked[1];
  const gap = best - second.evaluation.val.metrics.roc_auc;
  const cvStd = champion.cross_validation.best_score_std;
  const ds = champion.dataset;
  const val = champion.evaluation.val;
  const test = champion.evaluation.test;
  const speed = second.training_seconds / champion.training_seconds;

  return (
    <Card
      title="Comment le meilleur modèle a été choisi"
      subtitle="Trois groupes de patients, utilisés dans cet ordre. Aucun patient n'apparaît dans deux groupes."
    >
      <div className="protocol">
        <div className="protocol-step">
          <span className="when">1 · Entraînement</span>
          <h3>Apprendre et régler</h3>
          <p className="who">{ds.n_patients.train} patients · {int(ds.n_cells.train)} cellules</p>
          <p>
            Chaque modèle apprend, et ses réglages (hyperparamètres) sont choisis par validation croisée
            en 5 plis découpés par patient, avec le ROC-AUC comme critère.
          </p>
        </div>
        <div className="protocol-step decides">
          <span className="when">2 · Validation : on décide ici</span>
          <h3>Fixer le seuil, choisir le champion</h3>
          <p className="who">{val.n_patients} patients · {int(val.n_cells)} cellules · {pct(val.positive_rate)} parasitées</p>
          <p>
            Les 6 modèles sont comparés <b>sur ces mêmes cellules</b>. Le meilleur ROC-AUC devient le
            champion, puis son seuil est fixé par l'indice de Youden ({fr(champion.threshold.value)}).
          </p>
        </div>
        <div className="protocol-step">
          <span className="when">3 · Test : en dernier</span>
          <h3>Mesurer, sans rien changer</h3>
          <p className="who">{test.n_patients} patients jamais vus · {int(test.n_cells)} cellules · {pct(test.positive_rate)} parasitées</p>
          <p>
            Évalué une seule fois, avec le modèle et le seuil figés. Il fournit les critères du cahier
            des charges et n'intervient dans aucune décision, ce qui garantit une mesure non biaisée.
          </p>
        </div>
      </div>

      <h3 style={{ marginTop: 22 }}>Classement sur la validation (le critère de choix)</h3>
      <div className="table-wrap">
        <table className="ranking">
          <thead>
            <tr>
              <th>Rang</th>
              <th>Modèle</th>
              <th className="num">ROC-AUC validation</th>
              <th className="wide-only" style={{ width: "34%" }} />
              <th className="num wide-only">Seuil retenu ensuite</th>
              <th className="num wide-only">Entraînement</th>
            </tr>
          </thead>
          <tbody>
            {ranked.map((c, i) => {
              const v = c.evaluation.val.metrics.roc_auc;
              // Barre relative à l'écart entre le premier et le dernier, pour rendre les écarts lisibles.
              const w = worst === best ? 100 : 15 + (85 * (v - worst)) / (best - worst);
              const champ = c.model_id === champion.model_id;
              return (
                <tr key={c.model_id} className={champ ? "champ" : undefined}>
                  <td>{i + 1}</td>
                  <td>{c.display_name}{champ ? " ★ champion" : ""}</td>
                  <td className="num">{fmt(v, 4)}</td>
                  <td className="wide-only"><span className="bar" style={{ width: `${w}%`, opacity: champ ? 1 : 0.45 }} /></td>
                  <td className="num wide-only">{fr(c.threshold.value)}</td>
                  <td className="num wide-only">{int(Math.round(c.training_seconds))} s</td>
                </tr>
              );
            })}
          </tbody>
        </table>
      </div>
      <p className="muted small wide-only">La longueur des barres exagère volontairement les écarts : tous les modèles sont entre {fmt(worst, 4)} et {fmt(best, 4)}.</p>

      <Comment label="Pourquoi le ROC-AUC et pas la sensibilité">
        Un modèle ne dit pas « parasitée » ou « saine » : il donne un score. Le ROC-AUC mesure seulement
        si les cellules parasitées ont un score plus haut que les saines. Pour {champion.display_name},
        c'est le cas dans <b>{pct(best, 2)} des paires</b> (une parasitée, une saine). Aucun seuil
        n'intervient. La sensibilité, elle, dépend du seuil : avec un seuil à 0, n'importe quel modèle
        atteint 100 %. On compare donc les modèles sur le ROC-AUC, puis on règle le seuil du gagnant.
      </Comment>
      <Comment label="Écart avec le deuxième modèle">
        {champion.display_name} devance {second.display_name} de {fmt(gap, 4)}, un écart inférieur à la
        variation entre plis de validation croisée (± {fmt(cvStd, 3)}) : les deux modèles ont des
        performances équivalentes.
        {speed > 1.5 ? <> À performance équivalente, {champion.display_name} s'entraîne {fmt(speed, 0)} fois plus vite ({int(Math.round(champion.training_seconds))} s contre {int(Math.round(second.training_seconds))} s).</> : null}{" "}
        Le choix, fixé avant l'évaluation sur le test, n'a pas été modifié ensuite.
      </Comment>
    </Card>
  );
}

export function ResultsPage() {
  const { list, cards, isLoading, error } = useModelCards();
  const [partition, setPartition] = useState<Partition>("test");

  if (!cards || !list) return <Loading error={error} isLoading={isLoading} />;

  const championId = list.champion_model_id ?? "";
  const champion = cards.find((c) => c.model_id === championId) ?? cards[0];
  const ev = champion.evaluation[partition];
  const m = ev.metrics;
  const isTest = partition === "test";
  const partitionText = isTest
    ? `Test : ${ev.n_patients} patients jamais vus, ${int(ev.n_cells)} cellules (${pct(ev.positive_rate)} parasitées). Mesure finale, faite après le choix.`
    : `Validation : ${ev.n_patients} patients, ${int(ev.n_cells)} cellules (${pct(ev.positive_rate)} parasitées). Les données sur lesquelles le champion a été choisi.`;
  const where = isTest ? "sur le test" : "sur la validation";

  const sens = extremes(cards, (c) => c.evaluation[partition].metrics.sensitivity);
  const spec = extremes(cards, (c) => c.evaluation[partition].metrics.specificity);
  const auc = extremes(cards, (c) => c.evaluation[partition].metrics.roc_auc);
  const nPos = m.tp + m.fn;
  const nNeg = m.tn + m.fp;

  const rf = cards.find((c) => c.model_id.startsWith("random_forest") && c.importances.native);
  const rfTop = rf?.importances.native?.values.slice().sort((a, b) => b.importance - a.importance).slice(0, 3) ?? [];
  const cv = champion.cross_validation.best_score_mean;
  const cvStd = champion.cross_validation.best_score_std;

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
          <strong>{champion.display_name}</strong>, choisi sur la validation (ROC-AUC{" "}
          {fmt(champion.evaluation.val.metrics.roc_auc, 4)}), puis mesuré une seule fois sur le test.
        </p>
      </div>

      <ChampionChoice cards={cards} champion={champion} />

      <div className="controls" style={{ margin: "8px 0 4px" }}>
        {selector}
        <span className="muted small">{partitionText}</span>
      </div>

      <Card
        title="Les critères du cahier des charges"
        subtitle="Un point par modèle. Attention : l'axe commence à 0,90 pour rendre les écarts visibles. Survoler ou toucher une ligne pour voir le calcul."
      >
        <CriteriaStrips cards={cards} partition={partition} championId={championId} />
        <Comment>
          Tous les modèles sont au-dessus de 0,90 sur chaque critère, avec des écarts de quelques
          millièmes. Sauf le ROC-AUC, ces critères dépendent du seuil : c'est pour cela que le champion
          n'a pas été choisi sur eux, et qu'il n'est pas forcément premier sur chaque ligne.
        </Comment>
      </Card>

      <Card
        title="Ce qui distingue vraiment les modèles"
        subtitle={`Sensibilité et spécificité de chaque modèle ${where}, au seuil de Youden. L'axe commence à 0,88. Survoler ou toucher un modèle pour le détail.`}
      >
        <SensSpecBars cards={cards} partition={partition} championId={championId} />
        <Comment>
          La spécificité est presque identique pour tous les modèles (entre{" "}
          {fr(spec.lo.evaluation[partition].metrics.specificity)} et{" "}
          {fr(spec.hi.evaluation[partition].metrics.specificity)}). La <b>sensibilité</b>, elle, va de{" "}
          {fr(sens.lo.evaluation[partition].metrics.sensitivity)} ({sens.lo.display_name},{" "}
          {int(sens.lo.evaluation[partition].metrics.fn)} parasites manqués) à{" "}
          {fr(sens.hi.evaluation[partition].metrics.sensitivity)} ({sens.hi.display_name},{" "}
          {int(sens.hi.evaluation[partition].metrics.fn)} manqués).
          {sens.hi.evaluation[partition].metrics.fn > 0 && (
            <> Malgré un ROC-AUC proche des autres ({fr(sens.lo.evaluation[partition].metrics.roc_auc)}),
              le modèle {sens.lo.display_name} manque{" "}
              {fmt(sens.lo.evaluation[partition].metrics.fn / sens.hi.evaluation[partition].metrics.fn, 1)} fois
              plus de parasites que le modèle {sens.hi.display_name}.</>
          )}{" "}
          Un seul chiffre ne suffit donc pas pour comparer des modèles : c'est sur la sensibilité que se
          joue l'intérêt médical.
        </Comment>
      </Card>

      <Card
        title="Matrices de confusion"
        subtitle="Ce que le modèle a décidé, comparé à la réalité. VP et VN : bonnes réponses. FN : parasites manqués. FP : fausses alertes."
      >
        <ConfusionMatrices cards={cards} partition={partition} championId={championId} />
        <Comment>
          {where[0].toUpperCase() + where.slice(1)}, le champion détecte <b>{int(m.tp)} cellules parasitées
          sur {int(nPos)}</b> et en manque {int(m.fn)} (faux négatifs). Il donne {int(m.fp)} fausses alertes
          sur {int(nNeg)} cellules saines. La case des faux négatifs est la plus grave : un parasite
          manqué peut faire passer un malade pour sain, alors qu'une fausse alerte coûte seulement une
          vérification au microscope.
        </Comment>
      </Card>

      <div className="grid-2">
        <Card
          title="Courbes ROC"
          subtitle="Sensibilité obtenue pour chaque taux de faux positifs, tous seuils confondus."
        >
          <RocChart cards={cards} partition={partition} championId={championId} />
          <Comment>
            Chaque courbe parcourt <b>tous les seuils possibles</b>, de 1 à 0 ; son aire est le ROC-AUC
            (ici de {fr(auc.lo.evaluation[partition].metrics.roc_auc)} à {fr(auc.hi.evaluation[partition].metrics.roc_auc)}).
            Plus une courbe colle au coin en haut à gauche, mieux le modèle sépare les deux classes. Le
            point marqué sur chaque courbe est le seuil retenu, fixé sur la validation.
          </Comment>
        </Card>
        <Card
          title="Ce qui pèse dans la décision"
          subtitle="Importance native des features (modèles qui en ont une)."
        >
          <Importances cards={cards} />
          <Comment>
            Le {champion.display_name} n'a pas d'importance native, d'où son absence ici.
            {rfTop.length > 0 && (
              <> Chez la forêt aléatoire, les trois mesures les plus utiles sont{" "}
                {rfTop.map((t, i) => (
                  <span key={t.feature}><code>{t.feature}</code>{i < rfTop.length - 2 ? ", " : i === rfTop.length - 2 ? " et " : ""}</span>
                ))}.</>
            )}{" "}
            Les mesures <code>chrom_*</code> décrivent les taches sombres de chromatine du parasite :
            les modèles s'appuient sur un signal que le microscopiste regarde aussi.
          </Comment>
        </Card>
      </div>

      <Card
        title="Stabilité du ROC-AUC : CV, validation, test"
        subtitle="Des valeurs proches aux trois étapes indiquent qu'il n'y a ni sur-apprentissage ni fuite. L'axe commence à 0,97."
      >
        <AucConsistency cards={cards} championId={championId} />
        <Comment>
          Le champion obtient {fr(cv)} en validation croisée, {fr(champion.evaluation.val.metrics.roc_auc)} en
          validation et {fr(champion.evaluation.test.metrics.roc_auc)} sur le test : les trois valeurs sont
          proches, donc le modèle tient sur des patients qu'il n'a jamais vus. Le trait autour du cercle
          montre la variation entre plis (± {fmt(cvStd, 3)}) : un écart entre deux modèles plus petit que
          ce trait n'est pas significatif.
        </Comment>
      </Card>

      <Card title="Tous les chiffres" subtitle={`Partition : ${isTest ? "test" : "validation"}.`}>
        <ResultsTable cards={cards} partition={partition} championId={championId} />
        <Comment>
          Le tableau rassemble tous les critères, la matrice de confusion, le seuil et la durée
          d'entraînement de chaque modèle. Attention : la précision et le F1 dépendent de la part de
          cellules parasitées ({pct(champion.evaluation.val.positive_rate)} en validation,{" "}
          {pct(champion.evaluation.test.positive_rate)} en test). Ils ne se comparent donc pas d'une
          partition à l'autre ; la sensibilité, la spécificité et le ROC-AUC, si.
        </Comment>
      </Card>
    </>
  );
}
