// Rend un graphique SVG lisible à toutes les tailles, et déclenche son animation.
//
// Largeur : avec un viewBox fixe de 1000 px, un téléphone de 375 px réduisait tout par
// trois et le texte devenait illisible. Ici, le graphique est redessiné à la largeur
// réelle de sa carte (sans dépasser `base`) : le texte garde sa taille.
//
// Animation : la classe « seen » est posée quand le graphique arrive à l'écran ;
// styles.css fait alors pousser les barres et tracer les courbes.
import { useLayoutEffect, useRef, useState } from "react";

export function useChart(base: number, min = 280) {
  const ref = useRef<HTMLDivElement>(null);
  const [W, setW] = useState(base);

  useLayoutEffect(() => {
    const el = ref.current;
    if (!el) return;
    const measure = () => {
      if (el.clientWidth) setW(Math.max(min, Math.min(base, el.clientWidth)));
    };
    measure();
    const resize = new ResizeObserver(measure);
    resize.observe(el);
    const view = new IntersectionObserver(
      ([entry]) => {
        if (!entry.isIntersecting) return;
        el.classList.add("seen");
        view.disconnect();
      },
      { threshold: 0.2 },
    );
    view.observe(el);
    return () => {
      resize.disconnect();
      view.disconnect();
    };
  }, [base, min]);

  return { ref, W };
}
