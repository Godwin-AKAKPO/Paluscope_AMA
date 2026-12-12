// Phase 0 : « Lecture d'un frottis », la démo Streamlit V0 reproduite à l'identique.
//
// Le calcul est fait par l'API (POST /api/v1/phase0/analyze), avec le code Python
// d'origine de la Phase 0 : mêmes images, mêmes chiffres, mêmes phrases.
// L'état (image choisie, seuil manuel) est partagé entre la page et la barre latérale
// (le réglage du seuil y était aussi dans l'app Streamlit) : d'où le contexte React.
import { keepPreviousData, useQuery } from "@tanstack/react-query";
import { createContext, useContext, useEffect, useState, type ReactNode } from "react";
import { ApiError } from "../api/client";
import { Comment, Loading } from "../components/ui";
import { fmt } from "../lib/format";
import { HistogramChart } from "./charts";
import { Callout, Figure, PhaseIntro, SectionTitle } from "./ui";

// ---------------------------------------------------------------------------
// État partagé
// ---------------------------------------------------------------------------
type Selection = { kind: "sample"; name: string } | { kind: "upload"; file: File };

type Phase0State = {
  threshold: number;
  setThreshold: (t: number) => void;
  selection: Selection | null;
  setSelection: (s: Selection | null) => void;
};

const Ctx = createContext<Phase0State | null>(null);

export function Phase0Provider({ children }: { children: ReactNode }) {
  const [threshold, setThreshold] = useState(0.45);
  const [selection, setSelection] = useState<Selection | null>(null);
  return <Ctx.Provider value={{ threshold, setThreshold, selection, setSelection }}>{children}</Ctx.Provider>;
}

const usePhase0 = () => {
  const v = useContext(Ctx);
  if (!v) throw new Error("Phase0Provider manquant");
  return v;
};

// ---------------------------------------------------------------------------
// Appel à l'API
// ---------------------------------------------------------------------------
type Interpretation = { Indicateur: string; Valeur: string; "En clair": string };
type Phase0Result = {
  source: string;
  shape: number[];
  dtype: string;
  threshold_manual: number;
  threshold_otsu: number;
  images: Record<"rgb" | "gray" | "manual" | "otsu" | "hue" | "saturation" | "value" | "cell" | "color" | "mask" | "overlay", string>;
  histogram: { counts: number[]; edges: number[] };
  report: {
    source: string;
    candidates: { n_candidates: number; mask_area_px: number };
    interpretations: Interpretation[];
    [k: string]: unknown;
  };
};

const SAMPLES = "/phases/phase0/samples";

async function fileOf(sel: Selection): Promise<File> {
  if (sel.kind === "upload") return sel.file;
  const blob = await (await fetch(`${SAMPLES}/${sel.name}`)).blob();
  return new File([blob], sel.name, { type: blob.type || "image/png" });
}

async function analyze(sel: Selection, threshold: number): Promise<Phase0Result> {
  const form = new FormData();
  form.append("file", await fileOf(sel));
  form.append("threshold", String(threshold));
  let r: Response;
  try {
    r = await fetch("/api/v1/phase0/analyze", { method: "POST", body: form });
  } catch {
    throw new ApiError(0, "API_UNREACHABLE", "L'API ne répond pas. Lancer `make api`.");
  }
  const body = await r.json().catch(() => null);
  if (!r.ok) throw new ApiError(r.status, body?.error?.code ?? "HTTP_ERROR", body?.error?.message ?? `Erreur HTTP ${r.status}`);
  return body;
}

/** Valeur qui ne change qu'après un court délai (le curseur ne relance pas 20 calculs). */
function useDebounced<T>(value: T, ms: number): T {
  const [v, setV] = useState(value);
  useEffect(() => {
    const id = setTimeout(() => setV(value), ms);
    return () => clearTimeout(id);
  }, [value, ms]);
  return v;
}

// ---------------------------------------------------------------------------
// Jeu d'exemple (data/raw de la Phase 0)
// ---------------------------------------------------------------------------
function exampleFamily(name: string): "parasitée" | "non parasitée" | null {
  if (name.includes("parasitized")) return "parasitée";
  if (name.includes("uninfected")) return "non parasitée";
  return null;
}

function sampleLabel(name: string): string {
  const family = exampleFamily(name);
  const stem = name.replace(/\.[^.]+$/, "");
  const nice = stem.replace("parasitized_", "").replace("uninfected_", "").replaceAll("_", " ");
  return family ? `${family[0].toUpperCase()}${family.slice(1)} — ${nice}` : name;
}

function useSamples() {
  return useQuery({
    queryKey: ["phase0", "samples"],
    queryFn: async () => (await (await fetch("/phases/phase0/samples.json")).json()) as string[],
    staleTime: Infinity,
  });
}

// ---------------------------------------------------------------------------
// Barre latérale (réglage, mode d'emploi)
// ---------------------------------------------------------------------------
export function Phase0SidebarPanel() {
  const { threshold, setThreshold, selection, setSelection } = usePhase0();
  return (
    <div className="side-panel">
      <p className="side-panel-title">Frottis mince · aide à la lecture · V0</p>
      <label className="side-label" htmlFor="seuil-manuel">
        <span><b>Réglage</b> · Seuil manuel</span>
        <span className="num">{fmt(threshold, 2)}</span>
      </label>
      <input
        id="seuil-manuel"
        type="range"
        min={0}
        max={1}
        step={0.05}
        value={threshold}
        onChange={(e) => setThreshold(Number(e.target.value))}
        className="range"
      />
      <p className="muted small">Sur l'image en gris : au-dessus de ce seuil, le pixel devient blanc.</p>
      <p className="side-label"><b>Comment lire</b></p>
      <p className="small">Le cadre rouge entoure une tache plus magenta que le cytoplasme. Ce n'est pas un parasite confirmé.</p>
      <p className="small">L'étiquette « parasitée » ou « non parasitée » vient du jeu d'exemple. Elle sert à comparer votre lecture, pas à valider un diagnostic.</p>
      <p className="muted small">Prototype de recherche et de formation. Aucun diagnostic, aucun traitement.</p>
      {selection && (
        <button type="button" className="btn" style={{ width: "100%" }} onClick={() => setSelection(null)}>
          Changer d'image
        </button>
      )}
    </div>
  );
}

// ---------------------------------------------------------------------------
// Page
// ---------------------------------------------------------------------------
export function Phase0Page() {
  const { selection } = usePhase0();
  return selection ? <Reading selection={selection} /> : <Chooser />;
}

function Chooser() {
  const { setSelection } = usePhase0();
  const samples = useSamples();
  const [over, setOver] = useState(false);

  const pick = (files: FileList | null) => {
    const f = files?.[0];
    if (f) setSelection({ kind: "upload", file: f });
  };

  const list = samples.data ?? [];
  const groups: [string, string[]][] = [
    ["Cellules étiquetées parasitées", list.filter((n) => exampleFamily(n) === "parasitée")],
    ["Cellules étiquetées non parasitées", list.filter((n) => exampleFamily(n) === "non parasitée")],
    ["Autres images", list.filter((n) => exampleFamily(n) === null)],
  ];

  return (
    <>
      <PhaseIntro
        eyebrow="Phase 0 · Vision classique"
        title="Lecture d'un frottis"
        subtitle={
          <>
            Déposez une image, ou choisissez une cellule du jeu d'exemple. PaluScope enchaîne la qualité de la
            photo et les taches à regarder. <strong>Ce n'est pas un diagnostic médical.</strong>
          </>
        }
      />
      <section className="card">
        <label
          className={`dropzone${over ? " over" : ""}`}
          onDragOver={(e) => { e.preventDefault(); setOver(true); }}
          onDragLeave={() => setOver(false)}
          onDrop={(e) => { e.preventDefault(); setOver(false); pick(e.dataTransfer.files); }}
        >
          <input type="file" accept=".png,.jpg,.jpeg,image/png,image/jpeg" hidden onChange={(e) => pick(e.target.files)} />
          <strong>Déposez une image de frottis</strong>
          <span className="muted small">PNG, JPG ou JPEG · cliquer pour choisir un fichier</span>
        </label>
        <p>… ou choisissez une cellule du jeu d'exemple :</p>
        <Loading error={samples.error} isLoading={samples.isLoading} />
        {samples.data && list.length === 0 && <Callout tone="info">Aucune image d'exemple dans data/raw pour le moment.</Callout>}
        {groups.map(([title, names]) =>
          names.length ? (
            <div key={title} className="gallery-group">
              <h3>{title}</h3>
              <div className="gallery-grid">
                {names.map((n) => (
                  <div key={n} className="gallery-item">
                    <div className="cell-frame"><img src={`${SAMPLES}/${n}`} alt="" /></div>
                    <p className="cell-label">{sampleLabel(n)}</p>
                    <button type="button" className="btn btn-primary" style={{ width: "100%" }}
                            onClick={() => setSelection({ kind: "sample", name: n })}>
                      Tester cette cellule
                    </button>
                  </div>
                ))}
              </div>
            </div>
          ) : null,
        )}
      </section>
    </>
  );
}

function comparisonNote(family: string | null, n: number): ["watch" | "calm", string] {
  if (family === "parasitée" && n === 0)
    return ["watch", "Cette cellule d'exemple est marquée « parasitée », mais aucun cadre n'apparaît. Une tache trop pâle peut échapper au filtre : regardez l'image quand même."];
  if (family === "parasitée")
    return ["calm", "Cette cellule d'exemple est marquée « parasitée », et des cadres ont été posés. Un cadre montre une zone à regarder. Ce n'est pas la confirmation d'un parasite."];
  if (family === "non parasitée" && n === 0)
    return ["calm", "Cette cellule d'exemple est marquée « non parasitée », et aucun cadre n'a été posé. Une tache très discrète peut tout de même être présente."];
  if (family === "non parasitée")
    return ["watch", "Cette cellule d'exemple est marquée « non parasitée », et pourtant des cadres ont été posés. Ce peut être un noyau ou un dépôt de colorant, pas forcément un parasite."];
  return ["calm", "C'est votre fichier : il n'y a pas d'étiquette de référence. Les cadres sont seulement des zones à regarder."];
}

const CARDS: [string, string][] = [
  ["Taches encadrées", "Taches repérées"],
  ["Luminosité", "Luminosité"],
  ["Netteté", "Netteté"],
  ["Contraste", "Contraste"],
  ["Variation des gris", "Variation des gris"],
  ["Zones presque blanches", "Zones presque blanches"],
  ["Zones presque noires", "Zones presque noires"],
  ["Surface des taches", "Surface des taches"],
];

function Step(props: { index: ReactNode; title: string; explanation: string; src: string; caption?: string }) {
  return (
    <Figure
      src={props.src}
      title={<><strong>{props.index}. {props.title}</strong> ({props.explanation})</>}
      caption={props.caption}
    />
  );
}

function Reading({ selection }: { selection: Selection }) {
  const { threshold } = usePhase0();
  const t = useDebounced(threshold, 180);
  const id = selection.kind === "sample" ? `s:${selection.name}` : `u:${selection.file.name}:${selection.file.size}:${selection.file.lastModified}`;
  const q = useQuery({
    queryKey: ["phase0", "analyze", id, t],
    queryFn: () => analyze(selection, t),
    placeholderData: keepPreviousData,
    staleTime: Infinity,
  });
  const [exported, setExported] = useState<string | null>(null);

  const family = selection.kind === "sample" ? exampleFamily(selection.name) : null;
  const sourceName = selection.kind === "sample" ? selection.name : selection.file.name;

  if (!q.data) {
    return (
      <>
        <PhaseIntro eyebrow="Phase 0 · Vision classique" title="Lecture en cours" />
        <Loading error={q.error} isLoading={q.isLoading} />
      </>
    );
  }
  const d = q.data;
  const rows = Object.fromEntries(d.report.interpretations.map((r) => [r.Indicateur, r]));
  const n = d.report.candidates.n_candidates;
  const [tone, note] = comparisonNote(family, n);

  const exportJson = () => {
    const name = `report_${sourceName.replace(/\.[^.]+$/, "")}.json`;
    const blob = new Blob([JSON.stringify(d.report, null, 2)], { type: "application/json" });
    const a = document.createElement("a");
    a.href = URL.createObjectURL(blob);
    a.download = name;
    a.click();
    URL.revokeObjectURL(a.href);
    setExported(name);
  };

  return (
    <div className="phase0-reading">
      <PhaseIntro eyebrow="Phase 0 · Vision classique" title="Lecture en cours" />
      {q.error ? <Loading error={q.error} isLoading={false} /> : null}

      <section className="card">
        <SectionTitle sub="Les étapes suivent l'ordre du code, de la photo jusqu'aux cadres.">Parcours de l'image</SectionTitle>
        <div className="step-grid cols-2">
          <Step index={1} title="Image RGB" explanation="le fichier est lu et converti en trois canaux rouge, vert, bleu" src={d.images.rgb}
                caption={`shape=(${d.shape.join(", ")}) | dtype=${d.dtype}`} />
          <Step index={2} title="Niveaux de gris" explanation="to_gray mélange rouge, vert et bleu en une intensité entre 0 et 1" src={d.images.gray} />
        </div>
        <div className="step-grid cols-2">
          <Step index={3} title="Seuillage manuel" explanation="sur le gris : un pixel plus clair que T devient blanc, sinon noir" src={d.images.manual}
                caption={`pixel > ${fmt(d.threshold_manual, 2)} → blanc`} />
          <Step index={4} title="Seuillage d'Otsu" explanation="sur le même gris : T est choisi automatiquement pour séparer foncé et clair" src={d.images.otsu}
                caption={`pixel > ${fmt(d.threshold_otsu, 2)} → blanc`} />
        </div>

        <div>
          <p className="step-title"><strong>5. Histogramme</strong> (compte combien de pixels du gris ont chaque intensité)</p>
          <HistogramChart
            edges={d.histogram.edges}
            series={[{ name: "Gris", counts: d.histogram.counts, color: "#4682b4" }]}
            xLabel="Intensité"
            yLabel="Nombre de pixels"
            markers={[
              { value: d.threshold_manual, color: "#dc143c", label: `Manuel ${fmt(d.threshold_manual, 2)}`, dashed: true },
              { value: d.threshold_otsu, color: "#ff8c00", label: `Otsu ${fmt(d.threshold_otsu, 2)}` },
            ]}
          />
          <Comment label="Lecture">
            Chaque barre compte les pixels d'une même intensité de gris : les pixels sombres sont à
            gauche, les clairs à droite. Un seuil coupe l'histogramme en deux ; tout ce qui est au-dessus
            devient blanc dans le masque. Le trait rouge est votre seuil manuel ({fmt(d.threshold_manual, 2)}),
            le trait orange celui qu'Otsu choisit seul ({fmt(d.threshold_otsu, 2)}) pour séparer au mieux
            les groupes sombre et clair. Déplacez le curseur pour voir l'effet sur le masque.
          </Comment>
        </div>

        <p className="step-title">
          <strong>6. HSV</strong> (to_hsv sépare teinte, saturation et luminosité ; la détection repart de la couleur, pas du gris)
        </p>
        <div className="step-grid cols-3">
          <Step index="H" title="Teinte" explanation="le rose est près de 0, le magenta près de 1" src={d.images.hue} />
          <Step index="S" title="Saturation" explanation="couleur vive ou pâle" src={d.images.saturation} />
          <Step index="V" title="Luminosité" explanation="le fond noir est proche de 0" src={d.images.value} />
        </div>
        <div className="step-grid cols-2">
          <Step index={7} title="Cellule" explanation="on écarte le fond noir, là où la luminosité V est trop basse" src={d.images.cell} />
          <Step index={8} title="Pixels magenta" explanation="dans la cellule, teinte magenta et saturation plus forte que le cytoplasme rose" src={d.images.color} />
        </div>
        <div className="step-grid cols-2">
          <Step index={9} title="Masque nettoyé" explanation="on enlève les trous et les taches trop petites ou trop grandes" src={d.images.mask} />
          <Step index={10} title="Zones candidates" explanation="un cadre rouge entoure chaque tache, qui garde sa couleur" src={d.images.overlay}
                caption={`composantes connexes = ${n}`} />
        </div>
      </section>

      <section className="card">
        <SectionTitle sub={sourceName}>Fiche de lecture</SectionTitle>
        <div className="reading-grid">
          {CARDS.map(([label, key]) => (
            <div key={key} className="reading-card">
              <span className="reading-label">{label}</span>
              <span className="reading-value">{rows[key]?.Valeur}</span>
              <p>{rows[key]?.["En clair"]}</p>
            </div>
          ))}
        </div>
        <Callout tone={tone === "watch" ? "warning" : "info"}>{note}</Callout>
        <div className="controls">
          <button type="button" className="btn" onClick={exportJson}>Exporter le rapport JSON</button>
          {exported && <Callout tone="success">Rapport téléchargé : <code>{exported}</code></Callout>}
        </div>
      </section>
    </div>
  );
}
