// Barre de navigation fixe : transparente en haut de page, puis fond flouté au défilement.
import { Menu, X } from "lucide-react";
import { motion, useScroll, useSpring } from "framer-motion";
import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { nav, site } from "../../data/content";
import { Container } from "./Container";
import { Logo } from "./Logo";

export function Navbar() {
  const [scrolled, setScrolled] = useState(false);
  const [open, setOpen] = useState(false);
  // Trait carmin en haut : la part de la page déjà lue.
  const { scrollYProgress } = useScroll();
  const read = useSpring(scrollYProgress, { stiffness: 140, damping: 28 });

  useEffect(() => {
    const onScroll = () => setScrolled(window.scrollY > 12);
    onScroll();
    window.addEventListener("scroll", onScroll, { passive: true });
    return () => window.removeEventListener("scroll", onScroll);
  }, []);

  useEffect(() => {
    if (!open) return;
    const onKey = (e: KeyboardEvent) => e.key === "Escape" && setOpen(false);
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, [open]);

  return (
    <header
      className={`fixed inset-x-0 top-0 z-50 transition-all duration-500 ${
        scrolled || open ? "border-b border-line/80 bg-paper/85 backdrop-blur-xl" : "border-b border-transparent"
      }`}
    >
      <motion.div aria-hidden="true" className="absolute inset-x-0 top-0 h-0.5 origin-left bg-carmin" style={{ scaleX: read }} />
      <Container className="flex h-16 items-center justify-between">
        <a href="#top" aria-label="PaluScope, retour en haut de page">
          <Logo />
        </a>

        <nav aria-label="Navigation principale" className="hidden items-center gap-8 md:flex">
          {nav.map((item) => (
            <a key={item.href} href={item.href} className="text-sm text-ink-soft transition-colors hover:text-ink">
              {item.label}
            </a>
          ))}
        </nav>

        <div className="flex items-center gap-3">
          <Link
            to={site.projectPath}
            className="hidden rounded-full bg-ink px-4 py-2 text-sm font-medium text-paper transition-colors hover:bg-carmin sm:inline-flex"
          >
            Accéder au projet
          </Link>
          <button
            type="button"
            className="inline-flex h-10 w-10 items-center justify-center rounded-full md:hidden"
            aria-expanded={open}
            aria-controls="menu-mobile"
            aria-label={open ? "Fermer le menu" : "Ouvrir le menu"}
            onClick={() => setOpen((v) => !v)}
          >
            {open ? <X className="h-5 w-5" /> : <Menu className="h-5 w-5" />}
          </button>
        </div>
      </Container>

      {open && (
        <nav id="menu-mobile" aria-label="Navigation mobile" className="max-h-[calc(100dvh-4rem)] overflow-y-auto border-t border-line md:hidden">
          <Container className="flex flex-col py-4">
            {nav.map((item) => (
              <a key={item.href} href={item.href} onClick={() => setOpen(false)} className="py-3 text-lg text-ink">
                {item.label}
              </a>
            ))}
            <Link
              to={site.projectPath}
              className="mt-3 inline-flex justify-center rounded-full bg-ink px-4 py-3 text-sm font-medium text-paper"
            >
              Accéder au projet
            </Link>
          </Container>
        </nav>
      )}
    </header>
  );
}
