// Carrousel du hero : l'histoire du paludisme en 4 images (frottis → parasite →
// chromatine → détection). Fondu enchaîné, zoom lent (« Ken Burns »), barres de
// progression cliquables, pause au survol, au focus ou avec le bouton.
// Avec « réduire les animations », pas de zoom ni de défilement automatique.
import { AnimatePresence, motion, useReducedMotion } from "framer-motion";
import { Pause, Play } from "lucide-react";
import { useCallback, useEffect, useRef, useState } from "react";
import { hero } from "../../data/content";

const DURATION = 6500; // ms par image
const ease = [0.22, 1, 0.36, 1] as const;

export function HeroCarousel() {
  const slides = hero.slides;
  const reduce = useReducedMotion();
  const [index, setIndex] = useState(0);
  const [progress, setProgress] = useState(0);
  const [userPaused, setUserPaused] = useState(false);
  const [hover, setHover] = useState(false);
  const paused = userPaused || hover || !!reduce;
  const last = useRef<number | null>(null);

  const go = useCallback((i: number) => {
    setIndex((i + slides.length) % slides.length);
    setProgress(0);
  }, [slides.length]);

  // Minuterie : avance la barre de l'image courante, puis passe à la suivante.
  useEffect(() => {
    if (paused) {
      last.current = null;
      return;
    }
    let raf = 0;
    const tick = (t: number) => {
      if (last.current !== null) {
        const dt = t - last.current;
        setProgress((p) => {
          const next = p + dt / DURATION;
          if (next >= 1) {
            setIndex((i) => (i + 1) % slides.length);
            return 0;
          }
          return next;
        });
      }
      last.current = t;
      raf = requestAnimationFrame(tick);
    };
    raf = requestAnimationFrame(tick);
    return () => cancelAnimationFrame(raf);
  }, [paused, slides.length]);

  // Précharge les images suivantes.
  useEffect(() => {
    slides.forEach((s) => {
      const img = new Image();
      img.src = s.src;
    });
  }, [slides]);

  const slide = slides[index];

  return (
    <div
      className="relative"
      aria-roledescription="carrousel"
      aria-label="Le paludisme en quatre images"
      // Seule la souris met en pause : au doigt, « survol » et focus resteraient actifs
      // après un simple appui, et le carrousel ne repartirait plus.
      onPointerEnter={(e) => e.pointerType === "mouse" && setHover(true)}
      onPointerLeave={() => setHover(false)}
      onFocus={(e) => e.target.matches(":focus-visible") && setHover(true)}
      onBlur={(e) => !e.currentTarget.contains(e.relatedTarget as Node) && setHover(false)}
    >
      <motion.div
        onPanEnd={(_, info) => {
          if (Math.abs(info.offset.x) > 50 && Math.abs(info.offset.x) > Math.abs(info.offset.y)) go(index + (info.offset.x < 0 ? 1 : -1));
        }}
        className="relative aspect-[4/3] touch-pan-y overflow-hidden rounded-[28px] bg-paper-2 shadow-[0_40px_100px_-50px_rgba(60,20,30,0.45)] sm:aspect-[16/9] lg:aspect-[2/1]">
        <AnimatePresence initial={false}>
          <motion.img
            key={slide.src}
            src={slide.src}
            alt={slide.alt}
            className="absolute inset-0 h-full w-full object-cover"
            initial={{ opacity: 0, scale: reduce ? 1 : 1.18, x: reduce ? 0 : index % 2 ? "2.5%" : "-2.5%" }}
            animate={{ opacity: 1, scale: reduce ? 1 : 1.04, x: 0 }}
            exit={{ opacity: 0 }}
            transition={{ opacity: { duration: 1.1, ease }, scale: { duration: DURATION / 1000 + 1.2, ease: "linear" }, x: { duration: DURATION / 1000 + 1.2, ease: "linear" } }}
            draggable={false}
            decoding="async"
            fetchPriority={index === 0 ? "high" : "auto"}
          />
        </AnimatePresence>
        <div className="pointer-events-none absolute inset-0 rounded-[28px] ring-1 ring-inset ring-black/5" />
        <div className="pointer-events-none absolute inset-x-0 bottom-0 h-2/5 bg-gradient-to-t from-ink/25 to-transparent" />

        {/* Légende de l'image courante */}
        <div className="absolute bottom-4 left-4 right-4 sm:bottom-8 sm:left-8 sm:right-auto sm:max-w-md" aria-live="polite">
          <AnimatePresence mode="wait">
            <motion.div
              key={index}
              initial={{ opacity: 0, y: 14 }}
              animate={{ opacity: 1, y: 0 }}
              exit={{ opacity: 0, y: -8 }}
              transition={{ duration: 0.55, ease }}
              className="rounded-2xl bg-white/85 p-4 backdrop-blur-md sm:p-6"
            >
              <p className="text-xs font-medium tabular-nums text-carmin">
                {String(index + 1).padStart(2, "0")} / {String(slides.length).padStart(2, "0")}
              </p>
              <p className="mt-1.5 font-display text-lg font-semibold tracking-tight text-ink sm:text-2xl">{slide.title}</p>
              <p className="mt-1.5 hidden text-sm leading-relaxed text-ink-soft sm:block">{slide.text}</p>
            </motion.div>
          </AnimatePresence>
        </div>
      </motion.div>

      {/* Commandes : une barre par image (cliquable) et le bouton pause */}
      <div className="mt-5 flex items-center gap-4">
        <div className="grid flex-1 gap-3" style={{ gridTemplateColumns: `repeat(${slides.length}, minmax(0, 1fr))` }}>
          {slides.map((s, i) => (
            <button
              key={s.src}
              type="button"
              onClick={() => go(i)}
              aria-label={`Image ${i + 1} : ${s.title}`}
              aria-current={i === index ? "true" : undefined}
              className="group py-2 text-left"
            >
              <span className="block h-[3px] overflow-hidden rounded-full bg-line">
                <span
                  className="block h-full rounded-full bg-ink"
                  style={{ width: i < index ? "100%" : i === index ? `${(reduce ? 1 : progress) * 100}%` : "0%" }}
                />
              </span>
              <span className={`mt-2.5 hidden text-xs transition-colors md:block ${i === index ? "text-ink" : "text-muted group-hover:text-ink-soft"}`}>
                {s.title}
              </span>
            </button>
          ))}
        </div>
        {!reduce && (
          <button
            type="button"
            onClick={() => setUserPaused((v) => !v)}
            aria-label={userPaused ? "Reprendre le défilement" : "Mettre le défilement en pause"}
            className="flex h-10 w-10 shrink-0 items-center justify-center rounded-full border border-line bg-white text-ink transition-colors hover:border-ink/40"
          >
            {userPaused ? <Play className="h-4 w-4" /> : <Pause className="h-4 w-4" />}
          </button>
        )}
      </div>
    </div>
  );
}
