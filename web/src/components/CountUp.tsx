// Un nombre qui défile de 0 à sa valeur quand il arrive à l'écran.
// Accepte « 27 558 », « 282 M », « 94 % »… Tout autre texte est affiché tel quel,
// et la valeur finale est toujours exactement le texte reçu.
import { animate, useInView, useReducedMotion } from "framer-motion";
import { useEffect, useRef, useState, type ReactNode } from "react";

const NUMBER = /^(\d[\d\s\u00a0\u202f]*(?:[.,]\d+)?)(\s?(?:%|M))?$/;

export function CountUp({ value }: { value: ReactNode }) {
  const text = typeof value === "number" ? String(value) : value;
  const match = typeof text === "string" ? NUMBER.exec(text.trim()) : null;
  const digits = match?.[1].replace(/[\s\u00a0\u202f]/g, "").replace(",", ".") ?? "";
  const target = Number(digits);
  const active = !!match && target >= 5;
  const decimals = digits.split(".")[1]?.length ?? 0;
  const suffix = match?.[2] ?? "";

  const ref = useRef<HTMLSpanElement>(null);
  const inView = useInView(ref, { once: true });
  const reduce = useReducedMotion();
  // Nombre affiché pendant le défilement ; null = valeur finale. On part de 0 dès le
  // premier affichage, sinon la valeur finale clignoterait avant le compte.
  const [shown, setShown] = useState<string | null>(active && !reduce ? `0${suffix}` : null);

  useEffect(() => {
    if (!active || !inView || reduce) return;
    const format = new Intl.NumberFormat("fr-FR", { minimumFractionDigits: decimals, maximumFractionDigits: decimals });
    const run = animate(0, target, {
      duration: 1.4,
      ease: [0.22, 1, 0.36, 1],
      onUpdate: (v) => setShown(format.format(v) + suffix),
      onComplete: () => setShown(null),
    });
    return () => run.stop();
  }, [active, inView, reduce, target, decimals, suffix]);

  if (!active) return <>{value}</>;
  // Le texte final, transparent, réserve la place et reste lu par les lecteurs d'écran.
  return (
    <span ref={ref} style={{ position: "relative", display: "inline-block" }}>
      <span style={{ opacity: shown === null ? 1 : 0 }}>{value}</span>
      {shown !== null && <span aria-hidden="true" style={{ position: "absolute", left: 0, top: 0, whiteSpace: "nowrap" }}>{shown}</span>}
    </span>
  );
}
