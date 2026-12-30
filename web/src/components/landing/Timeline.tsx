// Les phases : une frise interactive. On choisit une phase (clic, flèches du clavier)
// et sa carte détaillée s'affiche. La phase en cours est sélectionnée au départ.
import { AnimatePresence, motion } from "framer-motion";
import { Check, CircleDashed, Loader } from "lucide-react";
import { useEffect, useRef, useState } from "react";
import type { KeyboardEvent } from "react";
import { statusLabels, timeline } from "../../data/content";
import type { PhaseStatus } from "../../data/content";
import { Container } from "./Container";
import { Reveal } from "./Reveal";
import { SectionHeading } from "./SectionHeading";

const statusStyle: Record<PhaseStatus, string> = {
  termine: "bg-ink text-paper",
  en_cours: "bg-carmin text-white",
  a_venir: "border border-line bg-paper text-muted",
};

function StatusIcon({ status }: { status: PhaseStatus }) {
  if (status === "termine") return <Check className="h-4 w-4" aria-hidden="true" />;
  if (status === "en_cours") return <Loader className="h-4 w-4" aria-hidden="true" />;
  return <CircleDashed className="h-4 w-4" aria-hidden="true" />;
}

export function Timeline() {
  const phases = timeline.phases;
  const initial = Math.max(0, phases.findIndex((p) => p.status === "en_cours"));
  const [active, setActive] = useState(initial);
  const tabs = useRef<(HTMLButtonElement | null)[]>([]);
  const phase = phases[active];
  const done = phases.filter((p) => p.status === "termine").length;

  // Sur mobile la liste défile horizontalement : on y amène la phase choisie,
  // sans faire défiler la page verticalement.
  const list = useRef<HTMLDivElement>(null);
  useEffect(() => {
    const el = list.current;
    const tab = tabs.current[active];
    if (!el || !tab || el.scrollWidth <= el.clientWidth) return;
    el.scrollTo({ left: tab.offsetLeft - el.offsetLeft - 8, behavior: "smooth" });
  }, [active]);

  const onKey = (e: KeyboardEvent<HTMLDivElement>) => {
    const delta = e.key === "ArrowRight" || e.key === "ArrowDown" ? 1 : e.key === "ArrowLeft" || e.key === "ArrowUp" ? -1 : 0;
    if (!delta) return;
    e.preventDefault();
    const next = (active + delta + phases.length) % phases.length;
    setActive(next);
    tabs.current[next]?.focus();
  };

  return (
    <section id="phases" aria-labelledby="phases-titre" className="py-20 sm:py-40">
      <Container>
        <SectionHeading id="phases-titre" eyebrow={timeline.eyebrow} title={timeline.title} subtitle={timeline.subtitle} />

        <Reveal className="mt-16">
          {/* Progression globale */}
          <div className="mb-8 flex items-center justify-between text-xs text-muted">
            <span>{timeline.start}</span>
            <span>
              {done} phase{done > 1 ? "s" : ""} terminée{done > 1 ? "s" : ""} sur {phases.length}
            </span>
            <span>{timeline.end}</span>
          </div>
          <div className="relative mb-10 h-1 overflow-hidden rounded-full bg-line" aria-hidden="true">
            <motion.div
              className="absolute inset-y-0 left-0 rounded-full bg-ink"
              initial={{ width: 0 }}
              whileInView={{ width: `${((done + 0.5) / phases.length) * 100}%` }}
              viewport={{ once: true }}
              transition={{ duration: 1.4, ease: [0.22, 1, 0.36, 1] }}
            />
          </div>

          <div className="grid gap-8 lg:grid-cols-12">
            <div
              ref={list}
              role="tablist"
              aria-label="Phases du projet"
              aria-orientation="vertical"
              onKeyDown={onKey}
              className="flex gap-2 overflow-x-auto pb-2 lg:col-span-5 lg:flex-col lg:overflow-visible lg:pb-0"
            >
              {phases.map((p, i) => {
                const selected = i === active;
                return (
                  <button
                    key={p.id}
                    ref={(el) => {
                      tabs.current[i] = el;
                    }}
                    role="tab"
                    id={`phase-tab-${p.id}`}
                    aria-selected={selected}
                    aria-controls="phase-panel"
                    tabIndex={selected ? 0 : -1}
                    onClick={() => setActive(i)}
                    className={`group relative flex min-w-[15rem] items-center gap-4 rounded-2xl border px-4 py-3.5 text-left transition-all duration-300 lg:min-w-0 ${
                      selected ? "border-ink/80 bg-white shadow-[0_8px_30px_-18px_rgba(0,0,0,0.35)]" : "border-transparent hover:border-line hover:bg-white/60"
                    }`}
                  >
                    <span className={`flex h-8 w-8 shrink-0 items-center justify-center rounded-full ${statusStyle[p.status]}`}>
                      <StatusIcon status={p.status} />
                    </span>
                    <span className="min-w-0 flex-1">
                      <span className="block text-xs text-muted">Phase {p.id} · {p.period}</span>
                      <span className="block truncate font-medium text-ink">{p.title}</span>
                    </span>
                    <span className="sr-only">{statusLabels[p.status]}</span>
                  </button>
                );
              })}
            </div>

            <div className="lg:col-span-7">
              <AnimatePresence mode="wait">
                <motion.article
                  key={phase.id}
                  id="phase-panel"
                  role="tabpanel"
                  aria-labelledby={`phase-tab-${phase.id}`}
                  initial={{ opacity: 0, y: 12 }}
                  animate={{ opacity: 1, y: 0 }}
                  exit={{ opacity: 0, y: -8 }}
                  transition={{ duration: 0.35, ease: [0.22, 1, 0.36, 1] }}
                  className="h-full rounded-[28px] border border-line bg-white p-6 sm:p-12"
                >
                  <div className="flex flex-wrap items-center gap-3">
                    <span className="font-display font-semibold text-7xl leading-none text-ink/10">{phase.id}</span>
                    <span className={`inline-flex items-center gap-1.5 rounded-full px-3 py-1 text-xs font-medium ${statusStyle[phase.status]}`}>
                      <StatusIcon status={phase.status} />
                      {statusLabels[phase.status]}
                    </span>
                    <span className="text-sm text-muted">{phase.period}</span>
                  </div>
                  <h3 className="mt-6 font-display font-semibold text-3xl tracking-tight text-ink sm:text-5xl">{phase.title}</h3>
                  <p className="mt-5 max-w-xl text-lg leading-relaxed text-ink-soft">{phase.objective}</p>

                  <div className="mt-10 grid gap-8 sm:grid-cols-2">
                    <div>
                      <h4 className="text-xs font-medium uppercase tracking-[0.16em] text-muted">Méthodes</h4>
                      <ul className="mt-4 space-y-2.5">
                        {phase.methods.map((m) => (
                          <li key={m} className="flex items-start gap-2.5 text-sm text-ink-soft">
                            <span className="mt-2 h-1 w-1 shrink-0 rounded-full bg-carmin" aria-hidden="true" />
                            {m}
                          </li>
                        ))}
                      </ul>
                    </div>
                    <div>
                      <h4 className="text-xs font-medium uppercase tracking-[0.16em] text-muted">Livrable</h4>
                      <p className="mt-4 text-base font-medium text-ink">{phase.deliverable}</p>
                    </div>
                  </div>
                </motion.article>
              </AnimatePresence>
            </div>
          </div>
        </Reveal>
      </Container>
    </section>
  );
}
