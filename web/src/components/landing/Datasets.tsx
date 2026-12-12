// Les données : une carte par dataset, puis une galerie filtrable (dataset, classe).
import { ImageOff } from "lucide-react";
import { useCallback, useMemo, useState } from "react";
import type { ReactNode } from "react";
import { data } from "../../data/content";
import type { DatasetImage } from "../../data/content";
import { Container } from "./Container";
import { DatasetCard } from "./DatasetCard";
import { ImageCarousel } from "./ImageCarousel";
import { Lightbox } from "./Lightbox";
import { Reveal } from "./Reveal";
import { SectionHeading } from "./SectionHeading";

type ClassFilter = "toutes" | "parasitee" | "saine";

function Chip({ active, onClick, children }: { active: boolean; onClick: () => void; children: ReactNode }) {
  return (
    <button
      type="button"
      aria-pressed={active}
      onClick={onClick}
      className={`rounded-full px-4 py-2 text-sm transition-colors ${
        active ? "bg-ink text-paper" : "border border-line bg-white text-ink-soft hover:border-ink/30 hover:text-ink"
      }`}
    >
      {children}
    </button>
  );
}

export function Datasets() {
  const [datasetId, setDatasetId] = useState<string>("tous");
  const [cls, setCls] = useState<ClassFilter>("toutes");
  const [open, setOpen] = useState<number | null>(null);

  const nameOf = useMemo(() => {
    const m = new Map<string, string>();
    data.datasets.forEach((d) => d.gallery.forEach((g) => m.set(g.src, d.name)));
    return m;
  }, []);

  const images = useMemo(() => {
    const pool = data.datasets.filter((d) => datasetId === "tous" || d.id === datasetId).flatMap((d) => d.gallery);
    const filtered = pool.filter((img) => cls === "toutes" || img.label === cls);
    // Alterne les classes pour une galerie équilibrée quand aucun filtre n'est actif.
    if (cls !== "toutes") return filtered;
    const p = filtered.filter((i) => i.label === "parasitee");
    const s = filtered.filter((i) => i.label === "saine");
    return Array.from({ length: Math.max(p.length, s.length) }, (_, i) => [p[i], s[i]]).flat().filter(Boolean) as DatasetImage[];
  }, [datasetId, cls]);

  const label = useCallback((img: DatasetImage) => data.classLabels[img.label], []);
  const caption = useCallback((img: DatasetImage) => `${nameOf.get(img.src) ?? ""} · ${data.classLabels[img.label]}`, [nameOf]);
  const close = useCallback(() => setOpen(null), []);
  const selected = data.datasets.find((d) => d.id === datasetId);

  return (
    <section id="donnees" aria-labelledby="donnees-titre" className="border-y border-line bg-white py-28 sm:py-40">
      <Container>
        <SectionHeading id="donnees-titre" eyebrow={data.eyebrow} title={data.title} subtitle={data.subtitle} />

        <div className="mt-16 grid gap-5 sm:grid-cols-2 lg:grid-cols-4">
          {data.datasets.map((d, i) => (
            <Reveal key={d.id} delay={0.08 * i} className="h-full">
              <DatasetCard d={d} />
            </Reveal>
          ))}
        </div>

        <Reveal className="mt-24">
          <div className="flex flex-col gap-6 lg:flex-row lg:items-end lg:justify-between">
            <div>
              <h3 className="font-display font-semibold text-3xl tracking-tight text-ink sm:text-4xl">Galerie</h3>
              <p className="mt-2 text-sm text-muted">Cliquez sur une image pour l'agrandir.</p>
            </div>
            <div className="flex flex-col gap-3">
              <div className="flex flex-wrap gap-2" role="group" aria-label="Filtrer par dataset">
                <Chip active={datasetId === "tous"} onClick={() => setDatasetId("tous")}>
                  Tous les datasets
                </Chip>
                {data.datasets.map((d) => (
                  <Chip key={d.id} active={datasetId === d.id} onClick={() => setDatasetId(d.id)}>
                    {d.name}
                  </Chip>
                ))}
              </div>
              <div className="flex flex-wrap gap-2" role="group" aria-label="Filtrer par classe">
                <Chip active={cls === "toutes"} onClick={() => setCls("toutes")}>
                  Toutes les classes
                </Chip>
                <Chip active={cls === "parasitee"} onClick={() => setCls("parasitee")}>
                  {data.classLabels.parasitee}
                </Chip>
                <Chip active={cls === "saine"} onClick={() => setCls("saine")}>
                  {data.classLabels.saine}
                </Chip>
              </div>
            </div>
          </div>

          <div className="mt-10" aria-live="polite">
            {images.length > 0 ? (
              <ImageCarousel key={`${datasetId}-${cls}`} images={images} onOpen={setOpen} label={label} />
            ) : (
              <div className="flex flex-col items-center justify-center rounded-3xl border border-dashed border-line px-6 py-20 text-center">
                <ImageOff className="h-8 w-8 text-muted" strokeWidth={1.5} aria-hidden="true" />
                <p className="mt-4 font-medium text-ink">Images à venir</p>
                <p className="mt-1 max-w-md text-sm text-muted">
                  Les images {selected ? `du dataset ${selected.name}` : "de ce filtre"} seront ajoutées dans
                  <code className="mx-1 rounded bg-paper-2 px-1.5 py-0.5 text-xs">public/dataset/{selected?.id ?? "<dataset>"}/</code>
                  puis déclarées dans <code className="rounded bg-paper-2 px-1.5 py-0.5 text-xs">src/data/content.ts</code>.
                </p>
              </div>
            )}
          </div>
        </Reveal>
      </Container>

      <Lightbox images={images} index={open} onClose={close} onIndex={setOpen} caption={caption} />
    </section>
  );
}
