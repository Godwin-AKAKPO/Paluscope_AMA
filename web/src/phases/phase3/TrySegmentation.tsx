// Phase 3 · Essayer le découpage : on envoie une photo, on voit ce que le programme garde
// et ce qu'il écarte. Même code Python que pour les photos ougandaises (POST /phase3/segment).
import { keepPreviousData, useQuery } from "@tanstack/react-query";
import { useState } from "react";
import { ApiError } from "../../api/client";
import { Loading, Segmented } from "../../components/ui";
import { fmt, int } from "../../lib/format";
import { Legend } from "../charts";
import { Callout, Kpi, KpiRow, PhaseIntro, SectionTitle } from "../ui";
import { P3 } from "./data";

type Status = "gardée" | "coupée par le bord" | "paquet inséparable" | "débris";
type Region = { id: number; status: Status; contour: [number, number][]; crop: string | null };
type Result = {
  source: string; original_width: number; original_height: number; width: number; height: number;
  image: string; regions: Region[]; n_kept: number; rejected: Partial<Record<Status, number>>;
  median_diameter: number | null; usable: boolean; seconds: number;
};
type Choice = { id: number; name: string; load: () => Promise<Blob> };
type Step = "photo" | "reperage" | "tri";

const COLOR: Record<Status, string> = {
  "gardée": "#1f8a5b", "coupée par le bord": "#6b7280", "paquet inséparable": "#d97706", "débris": "#7b4bb7",
};
const LABEL: Record<Status, string> = {
  "gardée": "Gardée", "coupée par le bord": "Coupée par le bord", "paquet inséparable": "Paquet inséparable", "débris": "Débris",
};
const STEP_TEXT: Record<Step, string> = {
  photo: "La photo telle que vous l'avez envoyée.",
  reperage: "Le programme cherche ce qui diffère du fond, puis sépare les globules qui se touchent. Un globule sans contour n'a pas été repéré, souvent parce qu'il est trop pâle.",
  tri: "Il garde les globules entiers et bien séparés. Les autres sont écartés, avec la raison. Un globule sans contour n'a pas été repéré.",
};

async function segment(choice: Choice): Promise<Result> {
  const form = new FormData();
  form.append("file", await choice.load(), choice.name);
  let r: Response;
  try {
    r = await fetch("/api/v1/phase3/segment", { method: "POST", body: form });
  } catch {
    throw new ApiError(0, "API_UNREACHABLE", "L'API ne répond pas. Lancer `make api`.");
  }
  const body = await r.json().catch(() => null);
  if (r.status === 415) throw new ApiError(415, "UNSUPPORTED_IMAGE", "Ce fichier n'est pas une image lisible. Essayez une photo PNG ou JPG.");
  if (!r.ok) throw new ApiError(r.status, body?.error?.code ?? "HTTP_ERROR", body?.error?.message ?? `Erreur HTTP ${r.status}`);
  return body;
}

const example = (i: number, name: string): Choice => ({
  id: i,
  name,
  load: async () => (await fetch(`${P3}/exemple_${i}.jpg`)).blob(),
});
const EXAMPLES = [example(0, "Photo Xiaomi"), example(1, "Photo Samsung")];

export function Phase3Try() {
  const [choice, setChoice] = useState<Choice | null>(null);
  const [over, setOver] = useState(false);
  const q = useQuery({
    queryKey: ["phase3", "segment", choice?.id],
    queryFn: () => segment(choice!),
    enabled: !!choice,
    staleTime: Infinity,
    retry: false,
    placeholderData: keepPreviousData,
  });
  const pick = (files: FileList | null) => {
    const f = files?.[0];
    if (f) setChoice({ id: Date.now(), name: f.name, load: async () => f });
  };

  return (
    <>
      <PhaseIntro
        eyebrow="Phase 3 · Essayer"
        title="Voir le découpage sur votre photo"
        subtitle="Envoyez la photo d'un frottis mince : vous verrez chaque globule que le programme garde ou écarte, et pourquoi."
      />
      <section className="card">
        <label
          className={`dropzone${over ? " over" : ""}`}
          onDragOver={(e) => { e.preventDefault(); setOver(true); }}
          onDragLeave={() => setOver(false)}
          onDrop={(e) => { e.preventDefault(); setOver(false); pick(e.dataTransfer.files); }}
        >
          <input type="file" accept="image/png,image/jpeg" className="file-input"
                 onChange={(e) => { pick(e.target.files); e.target.value = ""; }} />
          <strong>Déposez une photo de frottis mince</strong>
          <span className="muted small">PNG ou JPG, 10 Mo maximum · cliquer pour choisir un fichier</span>
        </label>
        <p>… ou essayez avec une photo ougandaise :</p>
        <div className="example-row">
          {EXAMPLES.map((e) => (
            <button key={e.id} type="button" className="example" aria-pressed={choice?.id === e.id} onClick={() => setChoice(e)}>
              <img src={`${P3}/exemple_${e.id}.jpg`} alt="" loading="lazy" />
              {e.name}
            </button>
          ))}
        </div>
        <p className="muted small">
          La photo est traitée par l'API du projet et n'est pas enregistrée. Exemples : Lacuna Malaria Datasets, CC BY 4.0.
        </p>
      </section>

      <div aria-live="polite">
        {q.isFetching && <Callout tone="info">Découpage en cours…</Callout>}
        {q.error && !q.isFetching && <Loading error={q.error} isLoading={false} />}
      </div>
      {q.data && !q.error && !q.isFetching && <Outcome key={choice?.id} r={q.data} />}
    </>
  );
}

function Outcome({ r }: { r: Result }) {
  const [step, setStep] = useState<Step>("tri");
  const [selected, setSelected] = useState<number | null>(null);
  const kept = r.regions.filter((x) => x.crop);
  const present = (Object.keys(COLOR) as Status[]).filter((s) => r.regions.some((x) => x.status === s));
  const current = r.regions.find((x) => x.id === selected);
  const nRejected = r.regions.length - r.n_kept;

  return (
    <>
      <KpiRow>
        <Kpi label="Objets repérés" value={int(r.regions.length)} badge={`en ${fmt(r.seconds, 1)} s`} tone="raw" />
        <Kpi label="Cellules gardées" value={int(r.n_kept)} badge="Prêtes à être mesurées" />
        <Kpi label="Objets écartés" value={int(nRejected)} badge="Avec la raison" tone="rej" />
        <Kpi label="Diamètre médian" value={r.median_diameter == null ? "—" : int(Math.round(r.median_diameter))}
             badge={`pixels · photo ${r.original_width} × ${r.original_height}`} tone="raw" />
      </KpiRow>
      {!r.usable && (
        <Callout tone="warning">
          Moins de 5 cellules gardées : la Phase 3 écarterait cette photo. Vérifiez que c'est bien la photo entière
          d'un frottis mince, nette, et pas une cellule seule ou une goutte épaisse.
        </Callout>
      )}

      <section className="card">
        <SectionTitle sub={STEP_TEXT[step]}>Ce que fait le découpage</SectionTitle>
        <Segmented
          label="Étape affichée"
          value={step}
          onChange={setStep}
          options={[{ value: "photo", label: "1. Photo" }, { value: "reperage", label: "2. Repérer" }, { value: "tri", label: "3. Trier" }]}
        />
        {step === "tri" && (
          <Legend items={present.map((s) => ({ color: COLOR[s], label: `${LABEL[s]} (${int(r.regions.filter((x) => x.status === s).length)})` }))} />
        )}
        <div className="seg-photo">
          <img src={r.image} alt={`Photo ${r.source} : ${r.n_kept} cellules gardées, ${nRejected} objets écartés`} />
          {step !== "photo" && (
            <svg key={step} viewBox={`0 0 ${r.width} ${r.height}`} aria-hidden="true">
              {r.regions.map((x, i) => {
                const color = step === "tri" ? COLOR[x.status] : "#2f6fb0";
                return (
                  <polygon
                    key={x.id}
                    points={x.contour.map((p) => p.join(",")).join(" ")}
                    fill={color}
                    fillOpacity={x.id === selected ? 0.5 : 0.16}
                    stroke={color}
                    strokeWidth={x.id === selected ? 4 : 2}
                    vectorEffect="non-scaling-stroke"
                    className="seg-region"
                    style={{ animationDelay: `${Math.min(i * 7, 1200)}ms` }}
                    onClick={() => setSelected(x.id)}
                  >
                    <title>{LABEL[x.status]}</title>
                  </polygon>
                );
              })}
            </svg>
          )}
        </div>
        <p className="muted small" aria-live="polite">
          {current ? <>Objet choisi : <b>{LABEL[current.status].toLowerCase()}</b>.</> : "Touchez un contour pour savoir si l'objet est gardé, et pourquoi."}
        </p>
      </section>

      {kept.length > 0 && (
        <section className="card">
          <SectionTitle sub="Détourées sur fond noir, comme les images du NIH. Touchez une cellule pour la retrouver sur la photo.">
            Les {int(kept.length)} cellules que le modèle recevrait
          </SectionTitle>
          <div className="seg-crops">
            {kept.map((x, i) => (
              <button key={x.id} type="button" aria-pressed={x.id === selected} aria-label={`Cellule ${i + 1}`}
                      onClick={() => { setSelected(x.id); if (step === "photo") setStep("tri"); }}>
                <img src={x.crop!} alt="" loading="lazy" />
              </button>
            ))}
          </div>
        </section>
      )}
      <p className="muted small">Cette page montre le découpage seulement. Elle ne dit pas si une cellule est parasitée.</p>
    </>
  );
}
