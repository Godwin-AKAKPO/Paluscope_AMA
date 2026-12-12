// Équipe et programme : deux profils et la mention du programme AMA PIIA.
import { ArrowUpRight } from "lucide-react";
import { team } from "../../data/content";
import { Container } from "./Container";
import { Reveal } from "./Reveal";
import { SectionHeading } from "./SectionHeading";

export function Team() {
  return (
    <section id="equipe" aria-labelledby="equipe-titre" className="py-28 sm:py-40">
      <Container>
        <SectionHeading id="equipe-titre" eyebrow={team.eyebrow} title={team.title} />
        <div className="mt-16 grid gap-5 lg:grid-cols-3">
          {team.members.map((m, i) => (
            <Reveal key={m.name} delay={0.08 * i}>
              <article className="flex h-full flex-col rounded-3xl border border-line bg-white p-8">
                <div className="flex h-16 w-16 items-center justify-center rounded-full bg-carmin-soft font-display font-semibold text-2xl text-carmin-dark" aria-hidden="true">
                  {m.initials}
                </div>
                <h3 className="mt-8 text-xl font-semibold tracking-tight text-ink">{m.name}</h3>
                <p className="mt-1 text-sm text-muted">{team.program.name}</p>
                {m.github && (
                  <a href={m.github} target="_blank" rel="noreferrer" className="mt-auto inline-flex items-center gap-1 pt-8 text-sm font-medium text-ink hover:text-carmin">
                    GitHub <ArrowUpRight className="h-3.5 w-3.5" aria-hidden="true" />
                    <span className="sr-only">de {m.name} (nouvel onglet)</span>
                  </a>
                )}
              </article>
            </Reveal>
          ))}
          <Reveal delay={0.16}>
            <article className="flex h-full flex-col justify-between rounded-3xl bg-ink p-8 text-paper">
              <div>
                <p className="text-xs uppercase tracking-[0.18em] text-paper/60">Programme</p>
                <h3 className="mt-6 font-display text-3xl font-semibold leading-tight tracking-tight">{team.program.name}</h3>
                <p className="mt-2 text-sm text-paper/70">{team.program.track}</p>
              </div>
              <p className="mt-10 text-sm leading-relaxed text-paper/80">{team.program.text}</p>
            </article>
          </Reveal>
        </div>
      </Container>
    </section>
  );
}
