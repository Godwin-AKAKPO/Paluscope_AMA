"""Prépare la page d'examen à l'œil : 100 erreurs au hasard et 48 images atypiques.

    uv run python -m paluscope_ml.phase3.review

Ouvrir ensuite artifacts/phase3/examen/index.html dans un navigateur. Les réponses restent
dans le navigateur ; le bouton « Télécharger » les enregistre dans un fichier CSV.
"""

from __future__ import annotations

import json

import pandas as pd
from PIL import Image, ImageDraw

from ..common import resolve_path

SEED, PER_KIND, N_ATYPICAL = 42, 50, 48
CAUSES = {
    "parasite manqué": [
        "Parasite visible mais petit ou pâle", "Photo floue ou sombre", "Mauvais découpage",
        "Je ne vois pas de parasite", "Autre", "Je ne sais pas",
    ],
    "fausse alerte": [
        "Ressemble à un vrai parasite non annoté", "Tache de colorant ou saleté",
        "Tache posée à côté ou sur le bord", "Mauvais découpage", "Rien de visible", "Autre",
        "Je ne sais pas",
    ],
    "atypique": [
        "Paquet de cellules collées", "Tache de colorant", "Évoque un globule blanc",
        "Évoque un parasite avancé", "Cellule abîmée ou coupée", "Autre", "Je ne sais pas",
    ],
}  # fmt: skip

PAGE = """<!doctype html><html lang="fr"><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1"><title>Examen Phase 3</title>
<style>body{font:16px/1.5 system-ui,sans-serif;margin:0;background:#faf8f5;color:#141414}
header{position:sticky;top:0;background:#fff;border-bottom:1px solid #e6e0d9;padding:12px 20px;
display:flex;flex-wrap:wrap;gap:10px;align-items:center;z-index:1}main{padding:20px}
button,select,input{font:inherit;padding:8px 10px;border:1px solid #cfc7bd;border-radius:10px;
background:#fff}button.on,#dl{background:#9e1b32;color:#fff;border-color:#9e1b32}
#g{display:grid;gap:18px;grid-template-columns:repeat(auto-fill,minmax(250px,1fr))}
.c{background:#fff;border:1px solid #e6e0d9;border-radius:16px;padding:12px;display:grid;gap:8px}
.c.ok{border-color:#2f7d4f;box-shadow:0 0 0 2px #2f7d4f33}.c img{width:100%;border-radius:10px;
background:#000;aspect-ratio:1;object-fit:contain}.c select,
.c input{width:100%;box-sizing:border-box}
</style><header><b>Examen Phase 3</b><span id="tabs"></span><span id="n"></span>
<button id="dl">Télécharger mes réponses</button></header><main><p id="help"></p>
<div id="g"></div></main><script>
const ITEMS=__ITEMS__,CAUSES=__CAUSES__,KEY="paluscope-examen-__VERSION__";
const HELP={"parasite manqué":"Le modèle a dit « saine », l'annotation dit « parasitée ». "+
"Pourquoi l'a-t-il ratée ? La cellule est dans le cadre bleu.",
"fausse alerte":"Le modèle a dit « parasitée », mais rien n'est annoté. "+
"Qu'est-ce qui l'a trompé ? La cellule est dans le cadre bleu.",
"atypique":"Cellules NIH très différentes des autres. Que voyez-vous ?"};
let ans=JSON.parse(localStorage.getItem(KEY)||"{}"),kind="parasite manqué";
const $=i=>document.getElementById(i),mk=(t,p)=>Object.assign(document.createElement(t),p);
function count(){$("n").textContent=ITEMS.filter(i=>ans[i.id]?.cause).length+" / "+ITEMS.length;}
function save(id,k,v){ans[id]={...ans[id],[k]:v};
localStorage.setItem(KEY,JSON.stringify(ans));count();}
function draw(){$("tabs").replaceChildren(...Object.keys(CAUSES).map(k=>mk("button",
{textContent:k,className:k===kind?"on":"",onclick(){kind=k;draw();scrollTo(0,0)}})));
$("help").textContent=HELP[kind];
$("g").replaceChildren(...ITEMS.filter(i=>i.kind===kind).map((i,n)=>{
const a=ans[i.id]||{},c=mk("div",{className:"c"+(a.cause?" ok":"")}),s=mk("select",{});
s.setAttribute("aria-label","Cause, image "+(n+1));
s.append(mk("option",{value:"",textContent:"Choisir…"}),
...CAUSES[kind].map(o=>mk("option",{value:o,textContent:o})));s.value=a.cause||"";
s.onchange=()=>{save(i.id,"cause",s.value);c.classList.toggle("ok",!!s.value)};
const t=mk("input",{placeholder:"Commentaire (facultatif)",value:a.comment||""});
t.oninput=()=>save(i.id,"comment",t.value);
c.append(mk("b",{textContent:"Image "+(n+1)}),
mk("img",{src:i.file,loading:"lazy",alt:"Cellule "+(n+1)}),s,t);return c}));count();}
$("dl").onclick=()=>{const q=v=>'"'+String(v||"").replaceAll('"','""')+'"';
const rows=ITEMS.map(i=>[i.id,i.kind,ans[i.id]?.cause,ans[i.id]?.comment].map(q).join(","));
const b=new Blob(["\\ufeffimage_id,type,cause,commentaire\\n"+rows.join("\\n")],{type:"text/csv"});
mk("a",{href:URL.createObjectURL(b),download:"examen_phase3.csv"}).click();};draw();
</script></html>"""


def main() -> None:
    out = resolve_path("artifacts/phase3/examen")
    out.mkdir(parents=True, exist_ok=True)
    items = []
    errors = pd.read_csv(resolve_path("artifacts/phase3/transfer/7_erreurs_a_examiner.csv"))
    for kind in ("parasite manqué", "fausse alerte"):
        chosen = errors[errors.outcome == kind].sample(PER_KIND, random_state=SEED)
        for r in chosen.itertuples():
            size = max(r.x1 - r.x0, r.y1 - r.y0)
            left = round((r.x0 + r.x1) / 2 - size * 0.9)
            top = round((r.y0 + r.y1) / 2 - size * 0.9)
            side = round(size * 1.8)
            with Image.open(r.filepath) as photo:
                crop = photo.convert("RGB").crop((left, top, left + side, top + side))
            crop = crop.resize((480, 480), Image.LANCZOS)
            f = 480 / side
            frame = [(r.x0 - left) * f, (r.y0 - top) * f, (r.x1 - left) * f, (r.y1 - top) * f]
            ImageDraw.Draw(crop).rectangle(frame, outline="#2f6fb0", width=2)
            crop.save(out / f"{r.image_id}.jpg", quality=88)
            items.append({"id": r.image_id, "kind": kind, "file": f"{r.image_id}.jpg"})
    atypical = pd.read_csv(resolve_path("artifacts/phase3/explore/3_atypiques_a_examiner.csv"))
    for r in atypical.head(N_ATYPICAL).itertuples():
        with Image.open(r.filepath) as cell:
            cell.convert("RGB").save(out / f"{r.image_id}.png")
        items.append({"id": r.image_id, "kind": "atypique", "file": f"{r.image_id}.png"})
    page = PAGE.replace("__ITEMS__", json.dumps(items, ensure_ascii=False))
    page = page.replace("__CAUSES__", json.dumps(CAUSES, ensure_ascii=False))
    page = page.replace("__VERSION__", str(len(errors)))
    (out / "index.html").write_text(page, encoding="utf-8")
    print(f"{len(items)} images à examiner : {out / 'index.html'}")


if __name__ == "__main__":
    main()
