"""Téléchargement automatique des images NIH Malaria dans data/raw/nih_malaria/.

Commande :
    uv run paluscope-download-data                 (appelée automatiquement par `make dataset`)
    uv run paluscope-download-data --source nih    (forcer la source officielle de la NLM)
    uv run paluscope-download-data --force         (retélécharger même si les images sont là)

Ce que fait le script :
    1. si les dossiers de classes de la configuration (Parasitized/, Uninfected/) contiennent
       déjà des images, il ne fait rien ;
    2. sinon, il télécharge le dataset :
         - depuis Kaggle (bibliothèque kagglehub, dataset
           « iarunava/cell-images-for-detecting-malaria ») ; Kaggle demande des identifiants
           (~/.kaggle/kaggle.json ou KAGGLE_USERNAME / KAGGLE_KEY) ;
         - sinon, depuis le lien officiel et public de la NLM (archive cell_images.zip) ;
    3. il retrouve les dossiers Parasitized/ et Uninfected/ dans ce qui a été téléchargé,
       quelle que soit leur profondeur, et copie les images à l'endroit prévu par
       ml/configs/dataset.yaml ;
    4. il affiche le nombre d'images obtenues par classe.

Les deux sources contiennent les mêmes 27 558 images (13 779 par classe).
"""

from __future__ import annotations

import argparse
import shutil
import sys
import tempfile
import urllib.request
import zipfile
from pathlib import Path
from typing import Any

from paluscope_core.io import SUPPORTED_EXTENSIONS

from .common import load_yaml, resolve_path

DEFAULT_CONFIG = "ml/configs/dataset.yaml"
KAGGLE_DATASET = "iarunava/cell-images-for-detecting-malaria"
NIH_URL = "https://data.lhncbc.nlm.nih.gov/public/Malaria/cell_images.zip"


def count_images(folder: Path) -> int:
    """Nombre d'images (extensions reconnues) directement dans un dossier."""
    if not folder.is_dir():
        return 0
    return sum(
        1 for p in folder.iterdir() if p.is_file() and p.suffix.lower() in SUPPORTED_EXTENSIONS
    )


def find_class_dir(root: Path, class_name: str) -> Path | None:
    """Le dossier nommé `class_name` qui contient le plus d'images, n'importe où sous `root`.

    Certaines versions de l'archive contiennent une copie en double
    (cell_images/cell_images/...) : on n'en garde qu'une.
    """
    candidates = [p for p in root.rglob(class_name) if p.is_dir()]
    candidates = [p for p in candidates if count_images(p) > 0]
    return max(candidates, key=count_images, default=None)


def _progress(block: int, block_size: int, total: int) -> None:
    done = block * block_size
    if total > 0:
        pct = min(100.0, 100.0 * done / total)
        print(f"\r  {done / 1e6:7.1f} / {total / 1e6:.1f} Mo ({pct:5.1f} %)", end="", flush=True)


def download_from_kaggle() -> Path:
    """Télécharge le dataset Kaggle (mis en cache par kagglehub) et renvoie son dossier."""
    import kagglehub

    print(f"Téléchargement depuis Kaggle : {KAGGLE_DATASET}")
    return Path(kagglehub.dataset_download(KAGGLE_DATASET))


def download_from_nih(url: str, workdir: Path) -> Path:
    """Télécharge et décompresse l'archive officielle de la NLM dans `workdir`."""
    archive = workdir / "cell_images.zip"
    print(f"Téléchargement depuis la NLM : {url}")
    urllib.request.urlretrieve(url, archive, reporthook=_progress)
    print()
    print("Décompression…")
    extract_dir = workdir / "extrait"
    with zipfile.ZipFile(archive) as zf:
        zf.extractall(extract_dir)
    archive.unlink()
    return extract_dir


def install_classes(source_root: Path, classes: list[dict[str, Any]]) -> dict[str, int]:
    """Copie chaque dossier de classe trouvé sous `source_root` vers sa destination."""
    counts: dict[str, int] = {}
    for cls in classes:
        found = find_class_dir(source_root, cls["name"])
        if found is None:
            raise RuntimeError(
                f"Dossier « {cls['name']} » introuvable dans les fichiers téléchargés."
            )
        target = resolve_path(cls["dir"])
        if target.exists():
            shutil.rmtree(target)
        target.parent.mkdir(parents=True, exist_ok=True)
        print(f"Copie de {count_images(found)} images → {target}")
        shutil.copytree(found, target)
        counts[cls["name"]] = count_images(target)
    return counts


def ensure_dataset(
    config: dict[str, Any], source: str = "auto", force: bool = False, nih_url: str = NIH_URL
) -> dict[str, int]:
    """Garantit que les images sont en place ; les télécharge si besoin."""
    classes = config["classes"]
    present = {c["name"]: count_images(resolve_path(c["dir"])) for c in classes}
    if not force and all(n > 0 for n in present.values()):
        detail = ", ".join(f"{k} : {v}" for k, v in present.items())
        print(f"Images déjà présentes ({detail}). Rien à télécharger.")
        return present

    errors: list[str] = []
    # Dossier temporaire sur le même disque que data/ (l'archive fait ~350 Mo).
    resolve_path("data").mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=resolve_path("data")) as tmp:
        workdir = Path(tmp)
        if source in ("auto", "kaggle"):
            try:
                return install_classes(download_from_kaggle(), classes)
            except Exception as exc:  # réseau, Kaggle indisponible, kagglehub absent…
                errors.append(f"Kaggle : {exc}")
                print(f"Kaggle a échoué ({exc}).")
                if source == "kaggle":
                    raise
                print("On passe à la source officielle de la NLM.")
        try:
            return install_classes(download_from_nih(nih_url, workdir), classes)
        except Exception as exc:
            errors.append(f"NLM : {exc}")
            raise RuntimeError(
                "Téléchargement impossible.\n  "
                + "\n  ".join(errors)
                + "\nPlacer les images à la main : voir data/README.md."
            ) from exc


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(
        description="Télécharge les images NIH Malaria si elles manquent."
    )
    parser.add_argument("--config", default=DEFAULT_CONFIG, help="fichier YAML de configuration")
    parser.add_argument(
        "--source",
        choices=["auto", "kaggle", "nih"],
        default="auto",
        help="auto = Kaggle, puis la NLM en cas d'échec",
    )
    parser.add_argument(
        "--force", action="store_true", help="retélécharger même si les images sont là"
    )
    args = parser.parse_args(argv)

    try:
        counts = ensure_dataset(load_yaml(args.config), source=args.source, force=args.force)
    except Exception as exc:
        print(f"\nErreur : {exc}", file=sys.stderr)
        sys.exit(1)
    print("Images prêtes : " + ", ".join(f"{k} = {v}" for k, v in counts.items()))


if __name__ == "__main__":
    main()
