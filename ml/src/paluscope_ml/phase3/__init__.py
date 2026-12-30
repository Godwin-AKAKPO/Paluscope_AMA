"""Phase 3 — Non supervisé et robustesse de domaine (cahier des charges, section 7).

Question centrale : le modèle apprend-il réellement le parasite, ou apprend-il
le laboratoire, la coloration ou l'appareil utilisé ?

    Volet A — explorer NIH sans étiquettes
        structure  mesures communes : part expliquée par un facteur, incertitude
        explore    points 1 à 3 : PCA, trois clusterings, images atypiques

    Volet B — tester ailleurs, sans réentraîner
        annotations     rectangles des experts → étiquette de chaque cellule
        build_external  points 4 et 5 : photos entières → tableau au format NIH
        transfer        points 6 à 8 : dérive, test, erreurs, couleurs normalisées

    figures    dessins des deux volets
"""
