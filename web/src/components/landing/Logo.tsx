// Logo PaluScope : un globule rouge stylisé (anneau carmin) avec un point de chromatine.
export function Logo({ className = "" }: { className?: string }) {
  return (
    <span className={`inline-flex items-center gap-2.5 ${className}`}>
      <svg viewBox="0 0 32 32" className="h-7 w-7" aria-hidden="true">
        <circle cx="16" cy="16" r="13" fill="none" stroke="currentColor" strokeOpacity="0.18" strokeWidth="2" />
        <circle cx="16" cy="16" r="8.5" fill="var(--color-carmin)" fillOpacity="0.12" stroke="var(--color-carmin)" strokeWidth="2" />
        <circle cx="19" cy="13.5" r="2.4" fill="var(--color-carmin)" />
      </svg>
      <span className="text-[17px] font-semibold tracking-tight">PaluScope</span>
    </span>
  );
}
