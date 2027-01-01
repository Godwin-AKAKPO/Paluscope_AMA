// Décor du hero : des globules rouges qui dérivent lentement, certains avec un point
// de chromatine. Purement décoratif ; immobile si l'utilisateur réduit les animations.
const CELLS = [
  { left: "4%", top: "16%", size: 74, time: 19, parasite: false },
  { left: "88%", top: "12%", size: 104, time: 25, parasite: true },
  { left: "62%", top: "6%", size: 46, time: 16, parasite: false },
  { left: "76%", top: "36%", size: 58, time: 21, parasite: false },
  { left: "40%", top: "28%", size: 36, time: 17, parasite: true },
  { left: "-3%", top: "46%", size: 92, time: 27, parasite: true },
  { left: "94%", top: "62%", size: 64, time: 20, parasite: false },
  { left: "52%", top: "84%", size: 52, time: 23, parasite: false },
];

export function FloatingCells() {
  return (
    <div className="pointer-events-none absolute inset-0 overflow-hidden" aria-hidden="true">
      {CELLS.map((c, i) => (
        <svg
          key={i}
          viewBox="0 0 40 40"
          className="floating-cell absolute"
          style={{ left: c.left, top: c.top, width: c.size, height: c.size, animationDuration: `${c.time}s`, animationDelay: `${-3 * i}s` }}
        >
          <circle cx="20" cy="20" r="18" fill="#d98a93" fillOpacity="0.16" stroke="#9e1b32" strokeOpacity="0.14" />
          <circle cx="20" cy="20" r="8" fill="#faf8f5" fillOpacity="0.6" />
          {c.parasite && <circle className="floating-parasite" cx="27" cy="14" r="2.6" fill="#9e1b32" fillOpacity="0.55" />}
        </svg>
      ))}
    </div>
  );
}
