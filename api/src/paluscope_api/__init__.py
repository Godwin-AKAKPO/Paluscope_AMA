"""paluscope_api — API REST de PaluScope (FastAPI).

Organisation en couches (chaque couche n'appelle que celle du dessous) :

    routers/   reçoivent la requête HTTP, valident les entrées, renvoient la réponse
       │       (aucun calcul scientifique ici)
       ▼
    services/  la logique : lecture des images, chargement des modèles, analyse
       │
       ▼
    paluscope_core / paluscope_ml   le calcul scientifique et les modèles

    schemas/   les formats EXACTS des réponses (Pydantic). FastAPI s'en sert pour
               valider les données ET pour générer la documentation Swagger.
    core/      configuration et gestion uniforme des erreurs.
"""

__version__ = "0.1.0"
