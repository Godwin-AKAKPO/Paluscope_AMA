// Landing page publique de PaluScope : la porte d'entrée vers le contenu du projet.
// Le texte est dans src/data/content.ts ; les sections dans src/components/landing/.
import { MotionConfig } from "framer-motion";
import { useEffect } from "react";
import { Datasets } from "../components/landing/Datasets";
import { Ethics } from "../components/landing/Ethics";
import { FinalCta } from "../components/landing/FinalCta";
import { Footer } from "../components/landing/Footer";
import { Hero } from "../components/landing/Hero";
import { Navbar } from "../components/landing/Navbar";
import { Pipeline } from "../components/landing/Pipeline";
import { Problem } from "../components/landing/Problem";
import { Team } from "../components/landing/Team";
import { Technologies } from "../components/landing/Technologies";
import { Timeline } from "../components/landing/Timeline";
import { site } from "../data/content";

export function HomePage() {
  useEffect(() => {
    document.title = `${site.name} · ${site.tagline}`;
  }, []);

  return (
    <MotionConfig reducedMotion="user">
      <div className="landing min-h-screen">
        <a
          href="#contenu"
          className="sr-only focus:not-sr-only focus:fixed focus:left-4 focus:top-4 focus:z-[60] focus:rounded-full focus:bg-ink focus:px-4 focus:py-2 focus:text-paper"
        >
          Aller au contenu
        </a>
        <Navbar />
        <main id="contenu">
          <Hero />
          <Problem />
          <Pipeline />
          <Timeline />
          <Datasets />
          <Technologies />
          <Team />
          <Ethics />
          <FinalCta />
        </main>
        <Footer />
      </div>
    </MotionConfig>
  );
}
