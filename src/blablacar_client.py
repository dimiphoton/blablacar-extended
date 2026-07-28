"""
Connexion au client BlaBlaCar-Client-Api.

Bibliothèque de référence : https://github.com/arrrlo/BlaBlaCar-Client-Api
(package PyPI : blablacar-api, module importable : blablacarapi)

Ce module centralise l'initialisation du client afin que les scripts
d'expérimentation et la webapp partagent la même configuration
(clé API, locale, devise) issue du fichier .env.

Note importante :
Le programme partenaire officiel de BlaBlaCar (dev.blablacar.com) n'est
plus ouvert aux nouvelles inscriptions. Si aucune clé API n'est
disponible, les scripts de ce projet peuvent fonctionner en mode "mock"
(voir scripts/collect_trips.py --mock) afin de développer et tester le
pipeline de données et la logique de correspondances sans dépendance
externe.
"""

from __future__ import annotations

import os
from dataclasses import dataclass

from dotenv import load_dotenv

load_dotenv()


class BlaBlaCarConfigError(RuntimeError):
    """Levée quand la configuration nécessaire au client API est absente."""


@dataclass(frozen=True)
class BlaBlaCarConfig:
    """Paramètres de connexion lus depuis les variables d'environnement."""

    api_key: str
    locale: str = "fr_FR"
    currency: str = "EUR"

    @classmethod
    def from_env(cls) -> "BlaBlaCarConfig":
        api_key = os.getenv("BLABLACAR_API_KEY", "")
        if not api_key or api_key == "your_api_key_here":
            raise BlaBlaCarConfigError(
                "BLABLACAR_API_KEY manquante ou non renseignée. "
                "Copiez .env.example vers .env et complétez votre clé, "
                "ou utilisez le mode --mock pour travailler sans API."
            )
        return cls(
            api_key=api_key,
            locale=os.getenv("BLABLACAR_LOCALE", "fr_FR"),
            currency=os.getenv("BLABLACAR_CURRENCY", "EUR"),
        )


def get_client(config: BlaBlaCarConfig | None = None):
    """
    Instancie et retourne un client BlaBlaCarApi prêt à l'emploi.

    Importé localement pour permettre au reste du projet (webapp en mode
    mock, tests) de fonctionner même si le package `blablacar-api` n'est
    pas installé.
    """
    from blablacarapi import BlaBlaCarApi  # import différé, voir docstring

    cfg = config or BlaBlaCarConfig.from_env()
    return BlaBlaCarApi(
        api_key=cfg.api_key,
        locale=cfg.locale,
        currency=cfg.currency,
    )


def search_trips(frm: str, to: str, client=None):
    """
    Recherche les trajets directs entre deux villes via l'API BlaBlaCar.

    Retourne l'objet `trips` renvoyé par la bibliothèque (attributs
    `.trips`, `.pager`, `.facets`, etc. — voir la doc du client).
    """
    api = client or get_client()
    return api.trips(frm=frm, to=to)
