"""Feature engineering : transformer une cellule en vecteur de nombres.

Un modèle de Machine Learning "classique" (régression logistique, SVM, forêt…)
ne lit pas d'images : il lit un tableau où chaque ligne est un exemple et
chaque colonne une caractéristique mesurée. Ce sous-package construit ces
colonnes, regroupées en familles (un fichier par famille) :

    geometric.py     forme de la cellule              geom_*
    colorimetric.py  couleurs et histogramme du gris  color_*, hist_*
    texture.py       textures GLCM et LBP             glcm_*, lbp_*
    gradients.py     contours (Sobel, HOG)            grad_*, hog_*
    chromatin.py     taches de chromatine (parasite)  chrom_*
    extractor.py     assemble le tout + FEATURE_VERSION
"""

from .extractor import (
    FEATURE_FAMILIES,
    FEATURE_VERSION,
    FeatureExtraction,
    extract_features,
    family_of,
    feature_names,
)

__all__ = [
    "FEATURE_FAMILIES",
    "FEATURE_VERSION",
    "FeatureExtraction",
    "extract_features",
    "family_of",
    "feature_names",
]
