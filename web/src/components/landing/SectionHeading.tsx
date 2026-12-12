// En-tête de section : sur-titre discret, grand titre serif, sous-titre optionnel.
import { Reveal } from "./Reveal";

interface Props {
  eyebrow: string;
  title: string;
  subtitle?: string;
  id?: string;
  align?: "left" | "center";
}

export function SectionHeading({ eyebrow, title, subtitle, id, align = "left" }: Props) {
  const center = align === "center";
  return (
    <Reveal className={center ? "mx-auto max-w-4xl text-center" : "max-w-4xl"}>
      <p className="mb-5 text-xs font-medium uppercase tracking-[0.18em] text-carmin">{eyebrow}</p>
      <h2 id={id} className="font-display text-4xl font-semibold leading-[1.06] tracking-[-0.03em] text-ink sm:text-5xl lg:text-[3.6rem]">
        {title}
      </h2>
      {subtitle && <p className="mt-6 text-lg leading-relaxed text-muted">{subtitle}</p>}
    </Reveal>
  );
}
