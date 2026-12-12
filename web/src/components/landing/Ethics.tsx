// Éthique et limites : encart sobre.
import { ShieldCheck } from "lucide-react";
import { ethics } from "../../data/content";
import { Container } from "./Container";
import { Reveal } from "./Reveal";

export function Ethics() {
  return (
    <section aria-labelledby="ethique-titre" className="pb-28 sm:pb-40">
      <Container>
        <Reveal>
          <div className="grid gap-10 rounded-[28px] border border-line bg-paper-2 p-8 sm:p-12 lg:grid-cols-12">
            <div className="lg:col-span-5">
              <ShieldCheck className="h-7 w-7 text-carmin" strokeWidth={1.5} aria-hidden="true" />
              <h2 id="ethique-titre" className="mt-6 font-display font-semibold text-3xl leading-tight tracking-tight text-ink sm:text-4xl">
                {ethics.title}
              </h2>
            </div>
            <ul className="space-y-4 lg:col-span-7 lg:pt-2">
              {ethics.points.map((p) => (
                <li key={p} className="flex gap-3 border-b border-line pb-4 text-base leading-relaxed text-ink-soft last:border-0 last:pb-0">
                  <span className="mt-2.5 h-1 w-1 shrink-0 rounded-full bg-carmin" aria-hidden="true" />
                  {p}
                </li>
              ))}
            </ul>
          </div>
        </Reveal>
      </Container>
    </section>
  );
}
