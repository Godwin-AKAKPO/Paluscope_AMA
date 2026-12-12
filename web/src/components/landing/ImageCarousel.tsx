// Carrousel d'images (Embla) : défilement automatique, pause au survol et au focus,
// glisser au doigt sur mobile, flèches, et ouverture en grand au clic.
import Autoplay from "embla-carousel-autoplay";
import useEmblaCarousel from "embla-carousel-react";
import { ChevronLeft, ChevronRight, Pause, Play } from "lucide-react";
import { useCallback, useEffect, useState } from "react";
import type { DatasetImage } from "../../data/content";

interface Props {
  images: DatasetImage[];
  onOpen: (index: number) => void;
  label: (img: DatasetImage) => string;
}

export function ImageCarousel({ images, onOpen, label }: Props) {
  const reduce = typeof window !== "undefined" && window.matchMedia("(prefers-reduced-motion: reduce)").matches;
  const [emblaRef, embla] = useEmblaCarousel({ loop: true, align: "start", dragFree: true }, [
    Autoplay({ delay: 2600, stopOnMouseEnter: true, stopOnInteraction: false, stopOnFocusIn: true, playOnInit: !reduce }),
  ]);
  const [playing, setPlaying] = useState(!reduce);

  useEffect(() => {
    if (!embla) return;
    const autoplay = embla.plugins().autoplay;
    const sync = () => setPlaying(autoplay?.isPlaying() ?? false);
    embla.on("autoplay:play", sync).on("autoplay:stop", sync);
    return () => {
      embla.off("autoplay:play", sync).off("autoplay:stop", sync);
    };
  }, [embla]);

  const toggle = useCallback(() => {
    const autoplay = embla?.plugins().autoplay;
    if (!autoplay) return;
    if (autoplay.isPlaying()) autoplay.stop();
    else autoplay.play();
  }, [embla]);

  return (
    <div className="relative" aria-roledescription="carrousel" aria-label="Images des datasets">
      <div className="overflow-hidden" ref={emblaRef}>
        <ul className="-ml-4 flex touch-pan-y">
          {images.map((img, i) => (
            <li key={img.src} className="min-w-0 shrink-0 grow-0 basis-1/2 pl-4 sm:basis-1/3 lg:basis-1/5" aria-roledescription="diapositive">
              <button
                type="button"
                onClick={() => onOpen(i)}
                className="group relative block w-full overflow-hidden rounded-2xl bg-ink"
                aria-label={`Agrandir : ${label(img)}, image ${i + 1} sur ${images.length}`}
              >
                <img
                  src={img.src}
                  alt={img.alt}
                  loading="lazy"
                  decoding="async"
                  width={320}
                  height={320}
                  className="aspect-square w-full object-cover transition-transform duration-700 ease-out group-hover:scale-[1.06]"
                />
                <span className="absolute bottom-2.5 left-2.5 rounded-full bg-white/85 px-2.5 py-1 text-[11px] font-medium text-ink backdrop-blur">
                  {label(img)}
                </span>
              </button>
            </li>
          ))}
        </ul>
      </div>

      <div className="mt-6 flex items-center justify-end gap-2">
        <button
          type="button"
          onClick={toggle}
          aria-label={playing ? "Mettre le défilement en pause" : "Reprendre le défilement"}
          className="flex h-10 w-10 items-center justify-center rounded-full border border-line bg-white text-ink transition-colors hover:border-ink/40"
        >
          {playing ? <Pause className="h-4 w-4" /> : <Play className="h-4 w-4" />}
        </button>
        <button
          type="button"
          onClick={() => embla?.scrollPrev()}
          aria-label="Images précédentes"
          className="flex h-10 w-10 items-center justify-center rounded-full border border-line bg-white text-ink transition-colors hover:border-ink/40"
        >
          <ChevronLeft className="h-4 w-4" />
        </button>
        <button
          type="button"
          onClick={() => embla?.scrollNext()}
          aria-label="Images suivantes"
          className="flex h-10 w-10 items-center justify-center rounded-full border border-line bg-white text-ink transition-colors hover:border-ink/40"
        >
          <ChevronRight className="h-4 w-4" />
        </button>
      </div>
    </div>
  );
}
