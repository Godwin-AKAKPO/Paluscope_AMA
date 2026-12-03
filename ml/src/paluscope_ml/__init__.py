"""paluscope_ml — Phase 2 : apprentissage supervisé sur features explicites.

Chaîne (cahier des charges, section 6) :

    Image → candidats → features → classificateur → parasite / non-parasite

Modules :
    common         utilitaires (YAML, JSON, versions logicielles, horodatage)
    build_dataset  images brutes → tableau de features + split par patient
    data           relit ce tableau et fournit X / y / groupes par partition
    models         les 6 classifieurs, emballés dans des Pipelines scikit-learn
    evaluate       métriques du cahier des charges, courbe ROC, seuil
    explain        importance native des features
    model_store    sauvegarde / relecture des modèles et de leurs model cards
    train          orchestre l'entraînement des 6 modèles et choisit le champion
"""
