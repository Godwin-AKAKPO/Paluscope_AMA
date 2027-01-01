// Hero : accroche, sous-titre, deux appels à l'action, puis le carrousel qui raconte
// le paludisme en quatre images.
import { motion } from "framer-motion";
import { ArrowDown, ArrowRight } from "lucide-react";
import { Fragment } from "react";
import { hero, site } from "../../data/content";
import { CountUp } from "../CountUp";
import { Container } from "./Container";
import { FloatingCells } from "./FloatingCells";
import { HeroCarousel } from "./HeroCarousel";

const ease = [0.22, 1, 0.36, 1] as const;

/** Les mots du titre montent l'un après l'autre. */
function Words({ text, from = 0 }: { text: string; from?: number }) {
  return text.split(" ").map((word, i) => (
    <Fragment key={i}>
      {i > 0 && " "}
      <motion.span
        className="inline-block"
        initial={{ opacity: 0, y: "0.6em" }}
        animate={{ opacity: 1, y: 0 }}
        transition={{ duration: 0.8, delay: 0.1 + 0.09 * (from + i), ease }}
      >
        {word}
      </motion.span>
    </Fragment>
  ));
}

export function Hero() {
  return (
    <section id="top" aria-labelledby="hero-title" className="relative overflow-hidden pt-28 sm:pt-36">
      <FloatingCells />
      <Container className="relative">
        <div className="grid gap-10 lg:grid-cols-12 lg:items-end">
          <div className="lg:col-span-8">
            <motion.p
              initial={{ opacity: 0, y: 12 }}
              animate={{ opacity: 1, y: 0 }}
              transition={{ duration: 0.8, ease }}
              className="mb-7 inline-flex items-center gap-2 rounded-full border border-line bg-white/60 px-3.5 py-1.5 text-xs text-muted"
            >
              <span className="h-1.5 w-1.5 rounded-full bg-carmin" aria-hidden="true" />
              {hero.eyebrow}
            </motion.p>
            <h1
              id="hero-title"
              className="font-display text-[clamp(2.6rem,6.4vw,6.2rem)] font-bold leading-[1.0] tracking-[-0.04em] text-ink"
            >
              <Words text={hero.title} />
              <br />
              <span className="text-carmin">
                <Words text={hero.titleAccent} from={hero.title.split(" ").length} />
              </span>
            </h1>
          </div>
          <motion.div
            initial={{ opacity: 0, y: 16 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ duration: 0.9, delay: 0.3, ease }}
            className="lg:col-span-4 lg:pb-3"
          >
            <p className="text-lg leading-relaxed text-ink-soft">{hero.subtitle}</p>
            <div className="mt-7 flex flex-wrap gap-3">
              <a
                href={hero.primaryCta.href}
                className="group inline-flex items-center gap-2 rounded-full bg-ink px-6 py-3.5 text-sm font-medium text-paper transition-colors hover:bg-carmin"
              >
                {hero.primaryCta.label}
                <ArrowRight className="h-4 w-4 transition-transform group-hover:translate-x-0.5" aria-hidden="true" />
              </a>
              <a
                href={hero.secondaryCta.href}
                className="inline-flex items-center gap-2 rounded-full border border-ink/15 px-6 py-3.5 text-sm font-medium text-ink transition-colors hover:border-ink/40"
              >
                {hero.secondaryCta.label}
                <ArrowDown className="h-4 w-4" aria-hidden="true" />
              </a>
            </div>
          </motion.div>
        </div>

        <motion.div
          initial={{ opacity: 0, y: 40 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ duration: 1.2, delay: 0.45, ease }}
          className="mt-14 sm:mt-16"
        >
          <HeroCarousel />
        </motion.div>

        <div className="mt-10 flex flex-col gap-8 border-t border-line pt-8 lg:flex-row lg:items-center lg:justify-between">
          <dl className="grid grid-cols-3 gap-4 sm:flex sm:gap-14">
            {hero.facts.map((f) => (
              <div key={f.label}>
                <dt className="sr-only">{f.label}</dt>
                <dd className="m-0">
                  <span className="block whitespace-nowrap font-display text-2xl min-[400px]:text-3xl font-semibold tracking-tight text-ink sm:text-4xl"><CountUp value={f.value} /></span>
                  <span className="mt-1 block text-xs leading-snug text-muted">{f.label}</span>
                </dd>
              </div>
            ))}
          </dl>
          <div className="text-xs text-muted lg:max-w-md lg:text-right">
            <p>{site.disclaimer}</p>
            <p className="mt-1">{hero.slidesNote}</p>
          </div>
        </div>
      </Container>
    </section>
  );
}
