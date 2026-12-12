// Visionneuse plein écran : Échap pour fermer, flèches pour naviguer.
// Le focus revient sur l'élément d'origine à la fermeture.
import { AnimatePresence, motion } from "framer-motion";
import { ChevronLeft, ChevronRight, X } from "lucide-react";
import { useEffect, useRef } from "react";
import type { DatasetImage } from "../../data/content";

interface Props {
  images: DatasetImage[];
  index: number | null;
  onClose: () => void;
  onIndex: (i: number) => void;
  caption: (img: DatasetImage) => string;
}

export function Lightbox({ images, index, onClose, onIndex, caption }: Props) {
  const closeRef = useRef<HTMLButtonElement>(null);
  const open = index !== null;

  useEffect(() => {
    if (!open) return;
    const previous = document.activeElement as HTMLElement | null;
    closeRef.current?.focus();
    const overflow = document.body.style.overflow;
    document.body.style.overflow = "hidden";
    const onKey = (e: KeyboardEvent) => {
      if (e.key === "Escape") onClose();
      if (e.key === "ArrowRight") onIndex(((index ?? 0) + 1) % images.length);
      if (e.key === "ArrowLeft") onIndex(((index ?? 0) - 1 + images.length) % images.length);
    };
    window.addEventListener("keydown", onKey);
    return () => {
      window.removeEventListener("keydown", onKey);
      document.body.style.overflow = overflow;
      previous?.focus();
    };
  }, [open, index, images.length, onClose, onIndex]);

  const img = open ? images[index] : null;

  return (
    <AnimatePresence>
      {img && (
        <motion.div
          role="dialog"
          aria-modal="true"
          aria-label="Visionneuse d'images"
          className="fixed inset-0 z-[100] flex items-center justify-center bg-ink/90 p-4 backdrop-blur-sm"
          initial={{ opacity: 0 }}
          animate={{ opacity: 1 }}
          exit={{ opacity: 0 }}
          onClick={onClose}
        >
          <motion.figure
            key={img.src}
            className="relative max-h-full w-full max-w-lg"
            initial={{ scale: 0.96, opacity: 0 }}
            animate={{ scale: 1, opacity: 1 }}
            transition={{ duration: 0.3, ease: [0.22, 1, 0.36, 1] }}
            onClick={(e) => e.stopPropagation()}
          >
            <img src={img.src} alt={img.alt} className="aspect-square w-full rounded-3xl object-cover [image-rendering:auto]" />
            <figcaption className="mt-4 flex items-center justify-between text-sm text-white/80">
              <span>{caption(img)}</span>
              <span className="tabular-nums">
                {(index ?? 0) + 1} / {images.length}
              </span>
            </figcaption>
          </motion.figure>

          <button
            ref={closeRef}
            type="button"
            onClick={onClose}
            aria-label="Fermer la visionneuse"
            className="absolute right-4 top-4 flex h-11 w-11 items-center justify-center rounded-full bg-white/10 text-white hover:bg-white/20"
          >
            <X className="h-5 w-5" />
          </button>
          {images.length > 1 && (
            <>
              <button
                type="button"
                onClick={(e) => {
                  e.stopPropagation();
                  onIndex(((index ?? 0) - 1 + images.length) % images.length);
                }}
                aria-label="Image précédente"
                className="absolute left-3 top-1/2 flex h-11 w-11 -translate-y-1/2 items-center justify-center rounded-full bg-white/10 text-white hover:bg-white/20 sm:left-6"
              >
                <ChevronLeft className="h-5 w-5" />
              </button>
              <button
                type="button"
                onClick={(e) => {
                  e.stopPropagation();
                  onIndex(((index ?? 0) + 1) % images.length);
                }}
                aria-label="Image suivante"
                className="absolute right-3 top-1/2 flex h-11 w-11 -translate-y-1/2 items-center justify-center rounded-full bg-white/10 text-white hover:bg-white/20 sm:right-6"
              >
                <ChevronRight className="h-5 w-5" />
              </button>
            </>
          )}
        </motion.div>
      )}
    </AnimatePresence>
  );
}
