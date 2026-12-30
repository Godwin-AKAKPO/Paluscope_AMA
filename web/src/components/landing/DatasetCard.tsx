// Carte d'un dataset : source, nombre d'images, type de frottis, classes, licence.
// Les informations inconnues (null dans content.ts) sont marquées « À compléter ».
import { ArrowUpRight } from "lucide-react";
import { CountUp } from "../CountUp";
import type { Dataset } from "../../data/content";

function Value({ v }: { v: string | null }) {
  return v ? <>{v}</> : <span className="italic text-muted/80">À compléter</span>;
}

export function DatasetCard({ d }: { d: Dataset }) {
  return (
    <article className="group flex h-full flex-col rounded-3xl border border-line bg-white p-7 transition-all duration-500 hover:-translate-y-1 hover:shadow-[0_24px_60px_-36px_rgba(60,20,30,0.4)]">
      <div className="flex items-start justify-between gap-4">
        <div>
          <h3 className="text-lg font-semibold tracking-tight text-ink">{d.name}</h3>
          <p className="mt-1 text-sm text-muted">{d.source}</p>
        </div>
        {d.usedSoFar ? (
          <span className="shrink-0 rounded-full bg-carmin-soft px-2.5 py-1 text-[11px] font-medium text-carmin-dark">Utilisé</span>
        ) : (
          <span className="shrink-0 rounded-full border border-line px-2.5 py-1 text-[11px] text-muted">Prévu</span>
        )}
      </div>

      <p className="mt-8 font-display font-semibold text-5xl leading-none tracking-tight text-ink">
        {d.images ? <CountUp value={d.images} /> : <Value v={null} />}
      </p>
      <p className="mt-2 text-xs text-muted">images</p>

      <dl className="mt-8 space-y-3 border-t border-line pt-6 text-sm">
        <div className="flex justify-between gap-4">
          <dt className="text-muted">Frottis</dt>
          <dd className="text-right text-ink">{d.smear}</dd>
        </div>
        <div className="flex justify-between gap-4">
          <dt className="text-muted">Espèce</dt>
          <dd className="text-right italic text-ink"><Value v={d.species} /></dd>
        </div>
        <div className="flex justify-between gap-4">
          <dt className="text-muted">Classes</dt>
          <dd className="text-right text-ink">{d.classes.join(" · ")}</dd>
        </div>
        <div className="flex justify-between gap-4">
          <dt className="text-muted">Licence</dt>
          <dd className="text-right text-ink"><Value v={d.license} /></dd>
        </div>
      </dl>

      {d.url && (
        <a
          href={d.url}
          target="_blank"
          rel="noreferrer"
          className="mt-auto inline-flex items-center gap-1 pt-8 text-sm font-medium text-ink underline-offset-4 hover:text-carmin hover:underline"
        >
          Page officielle
          <ArrowUpRight className="h-3.5 w-3.5" aria-hidden="true" />
          <span className="sr-only">du dataset {d.name} (nouvel onglet)</span>
        </a>
      )}
    </article>
  );
}
