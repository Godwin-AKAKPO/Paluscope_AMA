// Les cartes du tableau de bord apparaissent quand on les atteint en défilant.
// Une seule fois par carte. Rien n'est caché si l'utilisateur a demandé de réduire
// les animations, ou si le navigateur ne sait pas observer le défilement.
import { useEffect, type RefObject } from "react";

const CARDS =
  ".page-intro, .card, .kpi, .tile, .problem-card, .reading-card, .gallery-item, .protocol-step, .cm, .step-figure, .chart-comment, .pager-link";

export function useRevealCards(root: RefObject<HTMLElement | null>) {
  useEffect(() => {
    const main = root.current;
    if (!main || matchMedia("(prefers-reduced-motion: reduce)").matches || !("IntersectionObserver" in window)) return;

    const seen = new WeakSet<Element>();
    const view = new IntersectionObserver(
      (entries) => {
        // Les cartes qui arrivent ensemble se suivent à 60 ms d'écart.
        entries.filter((e) => e.isIntersecting).forEach((e, i) => {
          const el = e.target as HTMLElement;
          view.unobserve(el);
          el.style.setProperty("--delay", `${Math.min(i, 8) * 60}ms`);
          el.classList.add("in");
        });
      },
      { rootMargin: "0px 0px -6% 0px" },
    );
    const register = () =>
      main.querySelectorAll<HTMLElement>(CARDS).forEach((el) => {
        if (seen.has(el)) return;
        seen.add(el);
        el.classList.add("reveal");
        view.observe(el);
      });
    // Une fois l'animation finie, on retire les classes : une carte transformée
    // passerait sinon au-dessus des info-bulles de sa voisine.
    const finish = (e: AnimationEvent) => {
      if (e.animationName === "rise") (e.target as HTMLElement).classList.remove("reveal", "in");
    };

    register();
    const added = new MutationObserver(register); // contenu chargé après coup par l'API
    added.observe(main, { childList: true, subtree: true });
    main.addEventListener("animationend", finish);
    return () => {
      view.disconnect();
      added.disconnect();
      main.removeEventListener("animationend", finish);
    };
  }, [root]);
}
