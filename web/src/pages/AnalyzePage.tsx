// Page « Analyser une cellule » : envoie une image à POST /predictions/cell et
// affiche la réponse dans l'ordre où l'API la construit :
//   qualité → probabilité et décision → chromatine → avertissements.
//
// L'unité est une cellule isolée, comme dans le dataset NIH (un globule rouge
// détouré sur fond noir). Une photo de frottis entière n'est pas prévue en Phase 2.
import { useEffect, useState } from "react";
import { ApiError, type CellAnalysis } from "../api/client";
import { useModels, usePredictCell } from "../api/hooks";
import { Card, Comment, Status } from "../components/ui";
import { fmt, pct } from "../lib/format";
import { linear } from "../lib/scale";

const DECISIONS = {
  PARASITE_SUSPECTE: { kind: "critical", label: "Parasite suspecté" },
  AUCUN_PARASITE_DETECTE: { kind: "good", label: "Aucun parasite détecté" },
  NON_INTERPRETABLE: { kind: "warning", label: "Non interprétable" },
} as const;

const QUALITY = {
  ACCEPTABLE: { kind: "good", label: "Acceptable" },
  WARNING: { kind: "warning", label: "Avertissement" },
  REJECTED: { kind: "critical", label: "Rejetée" },
} as const;

/** Barre 0 → 1 avec la probabilité et le seuil du modèle. */
function ProbabilityBar({ p, threshold }: { p: number; threshold: number }) {
  const W = 460;
  const x = linear([0, 1], [8, W - 8]);
  return (
    <div className="chart" style={{ maxWidth: 520 }}>
      <svg viewBox={`0 0 ${W} 62`} role="img" aria-label={`Probabilité ${fmt(p)}, seuil ${fmt(threshold)}`}>
        <rect x={x(0)} y={18} width={x(1) - x(0)} height={12} rx={6} fill="var(--surface-2)" />
        <rect x={x(0)} y={18} width={Math.max(x(p) - x(0), 2)} height={12} rx={6} fill="var(--accent)" />
        {/* Le seuil : au-dessus → parasite suspecté */}
        <line x1={x(threshold)} x2={x(threshold)} y1={10} y2={38} stroke="var(--text-primary)" strokeWidth={2} />
        <text x={x(threshold)} y={8} textAnchor="middle">seuil {fmt(threshold)}</text>
        {[0, 0.25, 0.5, 0.75, 1].map((t) => (
          <text key={t} x={x(t)} y={54} textAnchor="middle">{fmt(t, 2)}</text>
        ))}
      </svg>
    </div>
  );
}

function Result({ r }: { r: CellAnalysis }) {
  const q = r.quality;
  const qm = q.metrics;
  const pred = r.prediction;
  const decision = DECISIONS[pred.decision as keyof typeof DECISIONS];
  const quality = QUALITY[q.status as keyof typeof QUALITY];

  return (
    <>
      <Card title="Décision" subtitle={`Modèle : ${pred.model.display_name} · traité en ${fmt(r.processing_ms, 0)} ms`}>
        <div className="result-head">
          <Status kind={decision.kind}>{decision.label}</Status>
          {pred.probability_parasitized != null ? (
            <span>
              Probabilité d'être parasitée : <strong className="num">{fmt(pred.probability_parasitized)}</strong>
            </span>
          ) : (
            <span className="muted">Pas de probabilité : l'image a été rejetée par le contrôle qualité.</span>
          )}
        </div>
        {pred.probability_parasitized != null && (
          <>
            <ProbabilityBar p={pred.probability_parasitized} threshold={pred.threshold} />
            <Comment label="Lecture">
              La barre place le score du modèle entre 0 et 1. Le trait vertical est le seuil{" "}
              {fmt(pred.threshold)}, fixé sur la validation : au-dessus, la cellule est déclarée
              parasitée. Plus le score est loin du seuil, plus la décision est nette.
            </Comment>
          </>
        )}
        {r.warnings.length > 0 && (
          <div>
            <h3>Avertissements</h3>
            <ul className="reasons">{r.warnings.map((w) => <li key={w}>{w}</li>)}</ul>
          </div>
        )}
      </Card>

      <div className="grid-2">
        <Card title="Contrôle qualité" actions={<Status kind={quality.kind}>{quality.label}</Status>}>
          {q.reasons.length > 0 && <ul className="reasons">{q.reasons.map((x) => <li key={x}>{x}</li>)}</ul>}
          <dl className="kv">
            <dt>Taille</dt><dd>{qm.width} × {qm.height} px</dd>
            <dt>Pixels de la cellule</dt><dd>{qm.cell_pixels} ({pct(qm.cell_area_fraction)} de l'image)</dd>
            <dt>Segmentation</dt><dd>{qm.segmentation_method}{qm.segmentation_fallback ? " (repli)" : ""}</dd>
            <dt>Netteté</dt><dd>{fmt(qm.sharpness, 2)}</dd>
            <dt>Luminosité</dt><dd>{fmt(qm.brightness)}</dd>
            <dt>Contraste RMS</dt><dd>{fmt(qm.contrast_rms, 4)}</dd>
            <dt>Surexposition / sous-exposition</dt><dd>{pct(qm.pct_overexposed)} / {pct(qm.pct_underexposed)}</dd>
          </dl>
        </Card>
        <Card title="Chromatine" subtitle="Taches sombres dans la cellule : le signal le plus important pour les modèles.">
          {r.chromatin ? (
            <dl className="kv">
              <dt>Nombre de taches</dt><dd>{r.chromatin.n_blobs}</dd>
              <dt>Surface des taches</dt><dd>{pct(r.chromatin.area_ratio, 2)} de la cellule</dd>
              <dt>Taille des taches (px)</dt><dd>{r.chromatin.blob_areas_px.join(", ") || "—"}</dd>
              <dt>Clarté médiane / seuil</dt><dd>{fmt(r.chromatin.lightness_median, 1)} / {fmt(r.chromatin.lightness_threshold, 1)}</dd>
            </dl>
          ) : (
            <p className="muted">Non calculée.</p>
          )}
        </Card>
      </div>
      <p className="disclaimer">{r.disclaimer}</p>
    </>
  );
}

export function AnalyzePage() {
  const models = useModels();
  const predict = usePredictCell();
  const [file, setFile] = useState<File | null>(null);
  const [preview, setPreview] = useState<string | null>(null);
  const [modelId, setModelId] = useState<string>("");
  const [over, setOver] = useState(false);

  // Aperçu local de l'image (rien n'est envoyé avant le clic sur « Analyser »).
  useEffect(() => {
    if (!file) return setPreview(null);
    const url = URL.createObjectURL(file);
    setPreview(url);
    return () => URL.revokeObjectURL(url);
  }, [file]);

  function choose(f: File | undefined) {
    if (!f) return;
    setFile(f);
    predict.reset();
  }

  const err = predict.error;

  return (
    <>
      <div className="page-intro">
        <h1>Analyser une cellule</h1>
        <p className="muted">
          Une image d'un seul globule rouge, comme celles du dataset NIH. L'API refait la chaîne
          complète : segmentation, contrôle qualité, 78 features, modèle, seuil.
        </p>
      </div>

      <Card title="Image">
        <label
          className={`dropzone ${over ? "over" : ""}`}
          onDragOver={(e) => { e.preventDefault(); setOver(true); }}
          onDragLeave={() => setOver(false)}
          onDrop={(e) => { e.preventDefault(); setOver(false); choose(e.dataTransfer.files[0]); }}
        >
          <input type="file" accept="image/*" hidden onChange={(e) => choose(e.target.files?.[0])} />
          {preview ? <img className="preview" src={preview} alt="Cellule choisie" /> : null}
          <strong>{file ? file.name : "Déposer une image ici, ou cliquer pour choisir"}</strong>
          <span className="muted small">PNG ou JPEG, 10 Mo au maximum</span>
        </label>
        <div className="controls">
          <label className="small muted" htmlFor="model">Modèle</label>
          <select id="model" value={modelId} onChange={(e) => setModelId(e.target.value)}>
            <option value="">Champion (par défaut)</option>
            {models.data?.models.map((m) => (
              <option key={m.model_id} value={m.model_id}>{m.display_name}</option>
            ))}
          </select>
          <button
            className="btn btn-primary"
            disabled={!file || predict.isPending}
            onClick={() => file && predict.mutate({ file, modelId: modelId || undefined })}
          >
            {predict.isPending ? "Analyse…" : "Analyser"}
          </button>
        </div>
        {err && (
          <div className="error-box">
            {err instanceof ApiError ? <><code>{err.code}</code> {err.message}</> : String(err)}
          </div>
        )}
      </Card>

      {predict.data && <Result r={predict.data} />}
    </>
  );
}
