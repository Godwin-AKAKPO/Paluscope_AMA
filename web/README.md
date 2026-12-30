# PaluScope Web : l'interface qui parle à l'API

Une interface React pour **voir** les résultats de la Phase 2 et **essayer** les modèles sur
une image. Elle ne calcule rien elle-même : tout vient de l'API (`/api/v1/...`).

> L'interface relève de la productisation (Phase 6 du cahier des charges). Elle a été
> construite en avance, à la demande de l'équipe, pour lire clairement les résultats de la
> Phase 2. Elle n'affiche que ces résultats.

## Lancer

La procédure complète (première installation comprise) est dans le
[README principal](../README.md#démarrer-le-projet). Il faut Node.js 20 ou plus récent.

```bash
make api           # terminal 1 : l'API sur http://localhost:8000
make web-install   # une seule fois : installe les dépendances (~90 Mo dans web/node_modules)
make web           # terminal 2 : l'interface sur http://localhost:5173
```

En développement, Vite renvoie les appels `/api/...` vers `localhost:8000` (voir
`vite.config.ts`). Pour le navigateur, interface et API ont la même adresse : aucun réglage
CORS n'est nécessaire.

## La landing page (`/`)

L'application a deux routes :

| Adresse | Contenu |
|---|---|
| `/` | La **landing page** publique de PaluScope : problème, approche, phases, données, technologies, équipe. Elle fonctionne sans l'API. |
| `/projet` | Le **tableau de bord** décrit ci-dessous (résultats, données, analyse d'une cellule). |

### Le tableau de bord par phase (`/projet`)

Une barre verticale à gauche permet d'avancer de phase en phase (boutons « Précédent / Suivant »
en bas de chaque page) :

| Phase | Pages | D'où viennent les données |
|---|---|---|
| **0** · Vision classique | Lecture d'un frottis (`#phase0`) : la démo Streamlit V0 reproduite | Calcul à la demande par l'API, `POST /api/v1/phase0/analyze`, avec le code Python d'origine de la Phase 0 recopié sans modification dans `api/src/paluscope_api/phase0/` |
| **1** · Données et features | Les 6 étapes de l'app Streamlit Phase 1 (`#p1-images` … `#p1-dataset`) | Fichiers statiques de `public/phases/phase1/`, produits par `scripts/export_phases.py` |
| **2** · ML supervisé | Données, Résultats des modèles, Analyser une cellule | L'API (pages décrites ci-dessous) |
| **3** · Non supervisé et robustesse | Le résultat, Explorer NIH, Photos d'Ouganda, Dérive et erreurs, Essayer le découpage (`#phase3` … `#p3-essayer`) | Fichiers statiques de `public/phases/phase3/`, produits par `make phase3-web` (à relancer après `make phase3-transfer`). « Essayer le découpage » (`#p3-essayer`) appelle l'API, `POST /api/v1/phase3/segment` |
| **4 à 6** | Une page « À venir » | Titre et période tirés de `src/data/content.ts` |

Pour régénérer les données des Phases 0 et 1 depuis le dépôt `PaluScope` (dossiers `Phase_0`, `Phase_1`) :

```bash
../PaluScope/.venv/bin/python web/scripts/export_phases.py --source ../PaluScope
```

- **Tout le texte** de la landing (phases, datasets, chiffres, métriques, équipe) est dans
  `src/data/content.ts`. Une valeur `null` s'affiche « À compléter » ou « À venir » : on
  n'invente jamais un chiffre.
- **Les images** sont dans `public/` : `public/images/frottis-hero.webp` (visuel du haut de
  page, composé de vraies cellules NIH) et `public/dataset/<dataset>/<classe>/*.webp`. Pour
  ajouter un dataset à la galerie : déposer ses images dans `public/dataset/<id>/`, puis les
  déclarer dans le champ `gallery` du dataset dans `content.ts`.
- **Les composants** sont dans `src/components/landing/` (un fichier par section).
- **Styles** : la landing utilise Tailwind CSS, sans sa feuille de réinitialisation, et
  `styles.css` est rangé dans une couche CSS séparée (voir `src/index.css`). Les deux
  interfaces ne se gênent donc pas.

## Les trois pages du tableau de bord

| Page | Ce qu'on y voit | Appels à l'API |
|---|---|---|
| **Données** | Le découpage par patient (train / val / test), l'absence de fuite, le contrôle qualité par classe | `GET /datasets/nih_malaria` |
| **Résultats des modèles** | D'abord « Comment le meilleur modèle a été choisi » : l'ordre entraînement → validation → test et le classement par ROC-AUC de validation. Puis les 5 critères du cahier des charges, les 6 matrices de confusion, les courbes ROC, les importances natives, la stabilité CV / val / test et le tableau complet. Un sélecteur Validation / Test pilote les graphiques. | `GET /models`, puis `GET /models/{id}` pour chaque modèle |
| **Analyser une cellule** | On dépose une image, on choisit un modèle, et on obtient la décision, la probabilité par rapport au seuil, la qualité et la chromatine | `POST /predictions/cell` |

Chaque graphique est suivi d'un court commentaire (« À retenir »). Sur la Phase 2, les
chiffres de ces commentaires sont lus dans l'API.

Rien n'est écrit en dur. Après un nouvel entraînement (`make train`, puis
`POST /models/reload`), les pages affichent les nouveaux chiffres.

## Lire les graphiques

- **Critères** : un point par modèle, pour chaque critère. L'axe **commence à 0,90**, car
  toutes les valeurs sont entre 0,91 et 0,99 : des barres partant de 0 auraient toutes la
  même longueur. Au survol, le calcul est redonné avec les vrais comptages.
- **Matrices de confusion** : les lignes sont la réalité, les colonnes la décision du
  modèle. Plus le carmin est foncé, plus la case pèse dans sa ligne. Une case foncée hors de la
  diagonale signale donc beaucoup d'erreurs.
- **Courbes ROC** : le mode « Zoom » agrandit le coin en haut à gauche, où les courbes se
  séparent. Le point plein marque le **point de fonctionnement** du modèle à son seuil.
  Au survol, on lit la sensibilité de chaque modèle pour un même taux de faux positifs.
- **Importances** : disponibles seulement pour la forêt aléatoire, l'arbre et la régression
  logistique. Pour cette dernière, la barre va à droite (+, vers « parasitée ») ou à gauche
  (−, vers « saine »).
- **Stabilité** : le cercle creux et son trait donnent la validation croisée (moyenne ±
  écart-type). Le carré donne la validation, le losange le test. Des valeurs proches
  signifient ni sur-apprentissage ni fuite.

Les définitions exactes des critères sont dans
[docs/comprendre/phase2/criteres.md](../docs/comprendre/phase2/criteres.md).

**Couleurs.** Chaque modèle garde la même couleur dans tous les graphiques. Ces couleurs
sont choisies pour rester distinctes pour les daltoniens. Le vert, l'orange et le rouge
sont réservés aux **états** (décision, qualité) et sont toujours accompagnés d'une icône et
d'un texte. Le tableau de bord reprend la palette et les polices de la landing page (clair uniquement).

## Rôle de chaque fichier

```text
web/
├── package.json            dépendances et commandes (dev, build, typecheck, gen:api)
├── vite.config.ts          serveur de développement + renvoi de /api vers FastAPI
├── tsconfig.json           réglages TypeScript (mode strict)
├── index.html              la page HTML qui charge l'application
└── src/
    ├── main.tsx            point d'entrée : monte React, configure TanStack Query
    ├── App.tsx             en-tête, navigation (#resultats, #donnees, #analyser), état de l'API
    ├── styles.css          toutes les couleurs (variables), alignées sur la landing, mise en page
    ├── api/
    │   ├── schema.d.ts     types GÉNÉRÉS depuis l'OpenAPI de l'API (ne pas modifier à la main)
    │   ├── client.ts       les appels HTTP et la lecture des erreurs {"error": {code, …}}
    │   └── hooks.ts        useModels, useModelCards, useDataset, usePredictCell, useHealth
    ├── lib/
    │   ├── criteria.ts     les 5 critères du cahier des charges et leur définition
    │   ├── models.ts       une couleur fixe par algorithme
    │   ├── format.ts       nombres à la française (0,990 ; 38,4 % ; 19 736)
    │   └── scale.ts        échelles et interpolation pour dessiner en SVG
    ├── components/
    │   ├── ui.tsx              carte, sélecteur, info-bulle, statut (icône + texte)
    │   ├── CriteriaStrips.tsx  un petit graphique par critère
    │   ├── ConfusionMatrices.tsx
    │   ├── RocChart.tsx
    │   ├── Importances.tsx
    │   ├── AucConsistency.tsx  ROC-AUC en CV, validation, test
    │   └── ResultsTable.tsx    tous les chiffres dans un tableau
    └── pages/
        ├── ResultsPage.tsx
        ├── DataPage.tsx
        └── AnalyzePage.tsx
```

## Choix techniques

| Choix | Pourquoi |
|---|---|
| **Vite + React + TypeScript** | Standard, rapide à démarrer. TypeScript signale une faute de champ avant l'exécution. |
| **Types générés** (`openapi-typescript`) | Les types de l'interface viennent du contrat de l'API. Si l'API change, `npm run gen:api` puis `npm run typecheck` montre ce qui casse. |
| **TanStack Query** | Gère le chargement, les erreurs et le cache. Deux composants qui demandent la même model card ne font qu'un appel. |
| **Graphiques en SVG, sans bibliothèque** | Contrôle complet (seuil, point de fonctionnement, zoom, info-bulles), et une dépendance de moins. |
| **Pas de routeur** | Trois pages suffisent. La page est gardée dans l'adresse (`#analyser`). |

## Commandes utiles

```bash
npm run typecheck   # vérifie les types
npm run build       # construit la version de production dans web/dist/
npm run gen:api     # régénère src/api/schema.d.ts (l'API doit tourner)
```

La version construite (`dist/`) est un ensemble de fichiers statiques. En production, il
faudra la servir derrière la même adresse que l'API, ou bien régler `PALUSCOPE_CORS_ORIGINS`.
