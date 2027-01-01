// Le problème : deux paragraphes de contexte et quatre chiffres clés, avec leur source.
import { ArrowUpRight } from "lucide-react";
import { problem } from "../../data/content";
import { CountUp } from "../CountUp";
import { Container } from "./Container";
import { Reveal } from "./Reveal";
import { SectionHeading } from "./SectionHeading";

export function Problem() {
  return (
    <section id="projet" aria-labelledby="probleme-titre" className="py-20 sm:py-40">
      <Container>
        <div className="grid gap-14 lg:grid-cols-12">
          <div className="lg:col-span-7">
            <SectionHeading id="probleme-titre" eyebrow={problem.eyebrow} title={problem.title} />
          </div>
          <div className="space-y-6 lg:col-span-5 lg:pt-14">
            {problem.paragraphs.map((p, i) => (
              <Reveal key={i} delay={0.1 * i}>
                <p className="text-lg leading-relaxed text-ink-soft">{p}</p>
              </Reveal>
            ))}
          </div>
        </div>

        <dl className="mt-20 grid grid-cols-1 border-t border-line sm:grid-cols-2 lg:grid-cols-4">
          {problem.stats.map((s, i) => (
            <Reveal key={s.label} delay={0.08 * i} className="border-b border-line py-10 sm:pr-8 lg:border-b-0 lg:border-r lg:pl-8 lg:first:pl-0 lg:last:border-r-0">
              <dt className="sr-only">{s.label}</dt>
              <dd>
                <span className="block whitespace-nowrap font-display text-5xl font-semibold leading-none tracking-[-0.03em] text-ink xl:text-6xl"><CountUp value={s.value} /></span>
                <span className="mt-4 block max-w-[16rem] text-sm leading-relaxed text-muted">{s.label}</span>
              </dd>
            </Reveal>
          ))}
        </dl>

        <a
          href={problem.source.url}
          target="_blank"
          rel="noreferrer"
          className="mt-8 inline-flex items-center gap-1 text-xs text-muted underline-offset-4 hover:text-ink hover:underline"
        >
          {problem.source.label}
          <ArrowUpRight className="h-3 w-3" aria-hidden="true" />
        </a>
      </Container>
    </section>
  );
}
