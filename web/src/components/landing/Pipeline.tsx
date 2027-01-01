// Notre approche : la chaîne Image → Qualité → … → Évaluation en schéma horizontal.
// Les étapes apparaissent l'une après l'autre et la ligne qui les relie se trace.
import { motion } from "framer-motion";
import { BarChart3, Brain, Image as ImageIcon, Layers, ScanLine, ShieldCheck } from "lucide-react";
import type { LucideIcon } from "lucide-react";
import { approach } from "../../data/content";
import { Container } from "./Container";
import { SectionHeading } from "./SectionHeading";

const icons: Record<string, LucideIcon> = {
  image: ImageIcon,
  qualite: ShieldCheck,
  segmentation: ScanLine,
  features: Layers,
  classification: Brain,
  evaluation: BarChart3,
};

const ease = [0.22, 1, 0.36, 1] as const;

export function Pipeline() {
  return (
    <section aria-labelledby="approche-titre" className="border-y border-line bg-white py-20 sm:py-40">
      <Container>
        <SectionHeading id="approche-titre" eyebrow={approach.eyebrow} title={approach.title} subtitle={approach.subtitle} />

        <div className="relative mt-20">
          {/* Ligne de liaison (desktop) */}
          <motion.div
            aria-hidden="true"
            className="absolute left-[8%] right-[8%] top-7 hidden h-px origin-left bg-gradient-to-r from-line via-carmin/50 to-line lg:block"
            initial={{ scaleX: 0 }}
            whileInView={{ scaleX: 1 }}
            viewport={{ once: true, margin: "-120px" }}
            transition={{ duration: 1.6, ease }}
          />
          {/* Un point lumineux parcourt la chaîne, comme une image qui la traverse. */}
          <span aria-hidden="true" className="pipeline-dot absolute top-[25px] hidden h-1.5 w-1.5 rounded-full bg-carmin lg:block" />
          <ol className="grid gap-10 sm:grid-cols-2 lg:grid-cols-6 lg:gap-6">
            {approach.steps.map((step, i) => {
              const Icon = icons[step.key] ?? Layers;
              return (
                <motion.li
                  key={step.key}
                  className="relative flex gap-5 lg:flex-col lg:items-center lg:text-center"
                  initial={{ opacity: 0, y: 20 }}
                  whileInView={{ opacity: 1, y: 0 }}
                  viewport={{ once: true, margin: "-120px" }}
                  transition={{ duration: 0.7, delay: 0.15 * i, ease }}
                >
                  <span style={{ animationDelay: `${i}s` }}
                    className="pipeline-step relative z-10 flex h-14 w-14 shrink-0 items-center justify-center rounded-2xl border border-line bg-paper text-ink transition-colors duration-300 hover:border-carmin hover:text-carmin">
                    <Icon className="h-6 w-6" strokeWidth={1.5} aria-hidden="true" />
                  </span>
                  <div>
                    <p className="text-xs tabular-nums text-muted">{String(i + 1).padStart(2, "0")}</p>
                    <h3 className="mt-1 text-lg font-semibold tracking-tight text-ink">{step.title}</h3>
                    <p className="mt-2 text-sm leading-relaxed text-muted">{step.text}</p>
                  </div>
                </motion.li>
              );
            })}
          </ol>
        </div>
      </Container>
    </section>
  );
}
