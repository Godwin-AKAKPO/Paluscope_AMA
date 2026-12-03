"""Classe de base commune à tous les schémas de l'API."""

from pydantic import BaseModel, ConfigDict


class Schema(BaseModel):
    """BaseModel Pydantic avec une configuration commune.

    `protected_namespaces=()` : par défaut, Pydantic réserve les noms commençant
    par "model_" (ses propres méthodes s'appellent model_dump, model_validate…)
    et avertit si un champ s'appelle ainsi. Or notre domaine a légitimement des
    champs "model_id". On désactive cette réserve, sans risque ici car aucun de
    nos champs ne porte le nom exact d'une méthode Pydantic.
    """

    model_config = ConfigDict(protected_namespaces=())
