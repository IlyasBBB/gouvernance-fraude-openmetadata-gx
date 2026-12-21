"""Outils communs de la phase 1 : chemins, connexion à la base, configuration."""
import os
from pathlib import Path

import pandas as pd
import yaml
from sqlalchemy import create_engine, text

RACINE = Path(__file__).resolve().parents[2]
CONFIG = RACINE / "config" / "phase1"
SORTIE = RACINE / "livrables" / "phase1"


def env():
    valeurs = dict(l.strip().split("=", 1) for l in open(RACINE / ".env", encoding="utf-8")
                   if "=" in l and not l.startswith("#"))
    os.environ.update(valeurs)
    os.environ["FRAUDE_DB_URL"] = (f"postgresql+psycopg2://{valeurs['POSTGRES_USER']}:{valeurs['POSTGRES_PASSWORD']}"
                                   f"@localhost:{valeurs['POSTGRES_PORT']}/{valeurs['POSTGRES_DB']}")
    return valeurs


_moteur = None


def moteur():
    global _moteur
    if _moteur is None:
        env()
        _moteur = create_engine(os.environ["FRAUDE_DB_URL"])
    return _moteur


def lire(requete, **params):
    with moteur().connect() as c:
        return pd.read_sql(text(requete), c, params=params)


def config(nom):
    return yaml.safe_load(open(CONFIG / nom, encoding="utf-8"))
