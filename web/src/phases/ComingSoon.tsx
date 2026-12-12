// Page « À venir » des phases pas encore intégrées au tableau de bord (3 à 6).
// Le titre, la période et l'objectif viennent de la frise de la landing (content.ts).
import { timeline } from "../data/content";
import { PhaseIntro } from "./ui";

export function comingSoonPage(id: number) {
  const phase = timeline.phases.find((p) => p.id === id)!;
  const status = phase.status === "en_cours" ? "En cours" : "À venir";
  function ComingSoon() {
    return (
      <>
        <PhaseIntro eyebrow={`Phase ${id} · ${status}`} title={phase.title} subtitle={phase.objective} />
        <section className="card coming-soon">
          <span className="coming-soon-badge">À venir</span>
          <p>Cette phase n'est pas encore disponible dans le tableau de bord. Son contenu sera ajouté ici quand elle sera terminée.</p>
          <p className="muted small">Période prévue : {phase.period}</p>
        </section>
      </>
    );
  }
  return ComingSoon;
}
