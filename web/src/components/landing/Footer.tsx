// Pied de page : liens, contact, licence et crédits des datasets.
import { footer, nav, site } from "../../data/content";
import { Container } from "./Container";
import { Logo } from "./Logo";

export function Footer() {
  return (
    <footer className="border-t border-line bg-paper py-16 text-sm">
      <Container>
        <div className="grid gap-12 lg:grid-cols-12">
          <div className="lg:col-span-4">
            <Logo />
            <p className="mt-4 max-w-xs leading-relaxed text-muted">{site.tagline}</p>
            <p className="mt-4 text-xs text-muted">{site.program}</p>
          </div>
          <nav aria-label="Liens du pied de page" className="lg:col-span-3">
            <h2 className="text-xs font-medium uppercase tracking-[0.16em] text-muted">Navigation</h2>
            <ul className="mt-4 space-y-2.5">
              {nav.map((n) => (
                <li key={n.href}>
                  <a href={n.href} className="text-ink-soft hover:text-ink">{n.label}</a>
                </li>
              ))}
              <li>
                <a href={site.repoUrl} target="_blank" rel="noreferrer" className="text-ink-soft hover:text-ink">GitHub</a>
              </li>
              {site.contactEmail && (
                <li>
                  <a href={`mailto:${site.contactEmail}`} className="text-ink-soft hover:text-ink">Contact</a>
                </li>
              )}
            </ul>
          </nav>
          <div className="lg:col-span-5">
            <h2 className="text-xs font-medium uppercase tracking-[0.16em] text-muted">Crédits des données</h2>
            <ul className="mt-4 space-y-2.5">
              {footer.credits.map((c) => (
                <li key={c.name} className="text-ink-soft">
                  {c.name} <span className="text-muted">· {c.by}</span>
                </li>
              ))}
            </ul>
          </div>
        </div>
        <div className="mt-14 flex flex-col gap-3 border-t border-line pt-8 text-xs text-muted sm:flex-row sm:justify-between">
          <p>© {new Date().getFullYear()} PaluScope · {site.license}</p>
          <p>{site.disclaimer}</p>
        </div>
      </Container>
    </footer>
  );
}
