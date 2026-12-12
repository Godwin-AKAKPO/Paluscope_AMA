import type { ReactNode } from "react";

/** Grille large (jusqu'à 1680 px) avec des marges latérales cohérentes pour toutes les sections. */
export function Container({ children, className = "" }: { children: ReactNode; className?: string }) {
  return <div className={`mx-auto w-full max-w-[1680px] px-5 sm:px-10 lg:px-16 xl:px-24 ${className}`}>{children}</div>;
}
