// Technologies : grille de logos monochromes (icônes simple-icons), couleur au survol.
import {
  siFastapi, siGithub, siJupyter, siKeras, siNumpy, siOpencv, siPandas, siPython, siPytorch, siScikitlearn, siStreamlit,
} from "simple-icons";
import type { SimpleIcon } from "simple-icons";
import { technologies } from "../../data/content";
import { Container } from "./Container";
import { Reveal } from "./Reveal";
import { SectionHeading } from "./SectionHeading";

// Seuls les logos listés ici sont embarqués. Pour en ajouter un : l'importer, l'ajouter
// à ce dictionnaire, puis le citer par son nom dans content.ts (technologies.items).
const lookup: Record<string, SimpleIcon | undefined> = {
  siFastapi, siGithub, siJupyter, siKeras, siNumpy, siOpencv, siPandas, siPython, siPytorch, siScikitlearn, siStreamlit,
};

export function Technologies() {
  return (
    <section aria-labelledby="tech-titre" className="border-y border-line bg-white py-28 sm:py-36">
      <Container>
        <SectionHeading id="tech-titre" eyebrow={technologies.eyebrow} title={technologies.title} />
        <ul className="mt-16 grid grid-cols-2 gap-px overflow-hidden rounded-3xl border border-line bg-line sm:grid-cols-3 lg:grid-cols-6">
          {technologies.items.map((t, i) => {
            const icon = t.icon ? lookup[t.icon] : undefined;
            return (
              <li key={t.name} className="bg-white">
                <Reveal delay={0.03 * i} y={10} className="group flex h-32 flex-col items-center justify-center gap-3 sm:h-36">
                  {icon ? (
                    <svg viewBox="0 0 24 24" className="h-8 w-8 text-ink/70 transition-colors duration-300 group-hover:text-ink" role="img" aria-hidden="true">
                      <path d={icon.path} fill="currentColor" />
                    </svg>
                  ) : (
                    <span className="flex h-8 items-center font-display font-semibold text-2xl text-ink/70 group-hover:text-ink" aria-hidden="true">
                      sk
                    </span>
                  )}
                  <span className="text-xs text-muted">{t.name}</span>
                </Reveal>
              </li>
            );
          })}
        </ul>
      </Container>
    </section>
  );
}
