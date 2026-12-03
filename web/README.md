# PaluScope Web : l'interface qui parle à l'API

Une interface React pour **voir** les résultats de la Phase 2 et **essayer** les modèles sur
une image. Elle ne calcule rien elle-même : tout vient de l'API (`/api/v1/...`).

> L'interface relève de la productisation (Phase 6 du cahier des charges). Elle a été
> construite en avance, à la demande de l'équipe, pour lire clairement les résultats de la
> Phase 2. Elle n'affiche que ces résultats.

## Lancer

Il faut Node.js 20 ou plus récent.

```bash
make api           # terminal 1 : l'API sur http://localhost:8000
make web-install   # une seule fois : installe les dépendances (~90 Mo dans web/node_modules)
make web           # terminal 2 : l'interface sur http://localhost:5173
```

En développement, Vite renvoie les appels `/api/...` vers `localhost:8000` (voir
`vite.config.ts`). Pour le navigateur, interface et API ont la même adresse : aucun réglage
CORS n'est nécessaire.

## Les trois pages

| Page | Ce qu'on y voit | Appels à l'API |
|---|---|---|
| **Résultats des modèles** | Les 5 critères du cahier des charges, les 6 matrices de confusion, les courbes ROC, les importances natives, la stabilité CV / val / test, le tableau complet. Un sélecteur Test / Validation pilote tout. | `GET /models`, puis `GET /models/{id}` pour chaque modèle |
| **Données** | Le découpage par patient (train / val / test), l'absence de fuite, le contrôle qualité par classe | `GET /datasets/nih_malaria` |
| **Analyser une cellule** | On dépose une image, on choisit un modèle, et on obtient la décision, la probabilité par rapport au seuil, la qualité et la chromatine | `POST /predictions/cell` |

Rien n'est écrit en dur. Après un nouvel entraînement (`make train`, puis
`POST /models/reload`), les pages affichent les nouveaux chiffres.

## Lire les graphiques

- **Critères** : un point par modèle, pour chaque critère. L'axe **commence à 0,90**, car
  toutes les valeurs sont entre 0,91 et 0,99 : des barres partant de 0 auraient toutes la
  même longueur. Au survol, le calcul est redonné avec les vrais comptages.
- **Matrices de confusion** : les lignes sont la réalité, les colonnes la décision du
  modèle. Plus le bleu est foncé, plus la case pèse dans sa ligne. Une case foncée hors de la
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
[docs/comprendre/criteres.md](../docs/comprendre/criteres.md).

**Couleurs.** Chaque modèle garde la même couleur dans tous les graphiques. Ces couleurs
sont choisies pour rester distinctes pour les daltoniens. Le vert, l'orange et le rouge
sont réservés aux **états** (décision, qualité) et sont toujours accompagnés d'une icône et
d'un texte. Le mode sombre suit le réglage du système.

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
    ├── styles.css          toutes les couleurs (variables), clair et sombre, mise en page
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
