"""paluscope_core — bibliothèque scientifique de PaluScope.

Ce package transforme une image de cellule sanguine en informations chiffrées :

    io            lire un fichier image et le convertir en tableau RGB
    color         conversions d'espaces couleur (gris, HSV, L*a*b*)
    quality       contrôle qualité technique (netteté, contraste, exposition)
    segmentation  isoler la cellule du fond, puis repérer la chromatine colorée
    features      transformer la cellule en vecteur de caractéristiques numériques
    registry      métadonnées des datasets et lecture des identifiants patient NIH
    splitting     découpage train / validation / test SANS fuite de patients

Avertissement : PaluScope est un prototype de recherche et de formation.
Il ne délivre aucun diagnostic clinique.
"""

__version__ = "2.0.0"
