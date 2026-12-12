# Données

Ce dossier n'est **pas versionné** : il est trop volumineux et entièrement reconstructible.
Seul ce README est suivi par Git.

```text
data/
├── raw/                 images d'origine, jamais modifiées
│   └── nih_malaria/
│       ├── Parasitized/ 13 779 images de cellules parasitées
│       └── Uninfected/  13 779 images de cellules saines
└── processed/           produit par `make dataset`
    └── nih_malaria/
        ├── features.parquet   une ligne par image : identifiants, qualité, features, split
        └── manifest.json      comment ce fichier a été produit (comptes, split, versions)
```

## Obtenir le dataset NIH

**Automatiquement** : `make dataset` (ou `make data-download` seul) télécharge les images si
elles manquent, depuis Kaggle (`iarunava/cell-images-for-detecting-malaria`) ou, à défaut,
depuis la NLM (lien public, utilisé automatiquement si Kaggle demande des identifiants), puis les range dans `data/raw/nih_malaria/`. Code :
`ml/src/paluscope_ml/download_data.py`.

**À la main**, sans connexion ou en cas d'échec :

1. Télécharger l'archive `cell_images.zip` depuis la page officielle de la NLM :
   <https://lhncbc.nlm.nih.gov/LHC-research/LHC-projects/image-processing/malaria-datasheet.html>
2. La décompresser pour obtenir les dossiers `Parasitized/` et `Uninfected/` dans
   `data/raw/nih_malaria/`.

Sur la machine de Godwin, `data/raw/nih_malaria` est un **lien symbolique** vers les
images déjà téléchargées pour la Phase 1, pour ne pas les dupliquer :

```bash
ln -s /chemin/vers/PaluScope/Phase_1/data/raw data/raw/nih_malaria
```

Le dossier contient aussi deux fichiers `Thumbs.db` (vignettes Windows). Ce ne sont pas des
images : `build_dataset` les ignore grâce au filtre sur les extensions.

## Identifiant patient

Le préfixe `C<n>` du nom de fichier identifie le **patient**. On compte 200 préfixes
(150 patients infectés, 50 sains), ce qui correspond à la cohorte publiée. C'est la clé du
découpage train/val/test : voir `packages/paluscope_core/src/paluscope_core/registry.py`.
