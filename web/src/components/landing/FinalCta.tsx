// Appel final : mène au contenu détaillé du projet (/projet).
import { ArrowRight } from "lucide-react";
import { Link } from "react-router-dom";
import { finalCta, site } from "../../data/content";
import { Container } from "./Container";
import { Reveal } from "./Reveal";

export function FinalCta() {
  return (
    <section aria-labelledby="cta-titre" className="bg-ink py-28 text-paper sm:py-40">
      <Container className="text-center">
        <Reveal>
          <h2 id="cta-titre" className="mx-auto max-w-4xl font-display font-semibold text-5xl leading-[1.02] tracking-tight sm:text-7xl">
            {finalCta.title}
          </h2>
          <p className="mx-auto mt-6 max-w-xl text-lg text-paper/70">{finalCta.text}</p>
          <Link
            to={site.projectPath}
            className="group mt-12 inline-flex items-center gap-2 rounded-full bg-paper px-8 py-4 text-sm font-medium text-ink transition-colors hover:bg-carmin hover:text-white"
          >
            {finalCta.label}
            <ArrowRight className="h-4 w-4 transition-transform group-hover:translate-x-0.5" aria-hidden="true" />
          </Link>
        </Reveal>
      </Container>
    </section>
  );
}
