# =============================================================================
# PaluScope API — commandes du projet
# =============================================================================
# Usage : `make <cible>`. `make help` liste les cibles.
# Chaque commande passe par `uv run`, qui utilise automatiquement le .venv du dépôt.

.PHONY: help install data-download dataset dataset-quick train phase3-explore phase3-external phase3-transfer phase3-web api web web-install test lint format clean-models

help:  ## Affiche cette aide
	@grep -E '^[a-zA-Z0-9_-]+:.*?## ' $(MAKEFILE_LIST) | awk 'BEGIN {FS = ":.*?## "}; {printf "  \033[36m%-16s\033[0m %s\n", $$1, $$2}'

install:  ## Crée le .venv et installe toutes les dépendances (core + ml + api + dev)
	uv sync

data-download:  ## Télécharge les images NIH dans data/raw/ si elles manquent (Kaggle, sinon NLM ; ~350 Mo)
	uv run paluscope-download-data --config ml/configs/dataset.yaml

dataset: data-download  ## Télécharge les images si besoin, puis construit le dataset de features (~5 min)
	uv run paluscope-build-dataset --config ml/configs/dataset.yaml

dataset-quick: data-download  ## Variante rapide : 300 images par classe (pour essayer la chaîne)
	uv run paluscope-build-dataset --config ml/configs/dataset.yaml --limit 300

# PYTHONUNBUFFERED=1 : affiche chaque ligne immédiatement (sinon Python garde
# ses messages en mémoire quand la sortie est redirigée vers un fichier).
train:  ## Entraîne les 6 modèles, les évalue et désigne le champion
	PYTHONUNBUFFERED=1 uv run paluscope-train --config ml/configs/training.yaml

phase3-explore:  ## Phase 3, points 1 à 3 : PCA, clusterings, images atypiques sur NIH (~2 min)
	uv run paluscope-phase3-explore

phase3-external:  ## Phase 3, points 4 et 5 : découpe les photos ougandaises et calcule les features
	uv run paluscope-phase3-external

phase3-transfer:  ## Phase 3, points 6 à 8 : dérive, test hors de NIH, normalisation des couleurs
	uv run paluscope-phase3-transfer

phase3-web:  ## Phase 3 : copie les résultats vers les pages du site
	uv run python web/scripts/export_phase3.py

api:  ## Lance l'API en mode développement → http://localhost:8000/docs
	uv run uvicorn paluscope_api.main:app --reload --port 8000

web-install:  ## Installe les dépendances du frontend (une seule fois, ~90 Mo)
	cd web && npm install

web:  ## Lance le frontend → http://localhost:5173 (l'API doit tourner : `make api`)
	cd web && npm run dev

test:  ## Lance tous les tests (core, ml, api)
	uv run pytest

lint:  ## Vérifie le style et les erreurs courantes
	uv run ruff check .

format:  ## Reformate le code automatiquement
	uv run ruff format . && uv run ruff check --fix .

clean-models:  ## Supprime les modèles entraînés (artifacts/)
	rm -rf artifacts/models artifacts/runs
