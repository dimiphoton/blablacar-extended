"""
Logique de correspondances multi-segments.

Quand aucun trajet direct A -> B n'existe (ou est sous-optimal), on
cherche des combinaisons à deux segments A -> C puis C -> B, où :
  - C est une ville intermédiaire pertinente,
  - le second trajet part après l'arrivée du premier,
  - le temps d'attente à C reste raisonnable.

Ce module travaille sur des lignes issues de `src.storage`
(sqlite3.Row ou dict) et ne dépend pas du format d'origine (API réelle
ou données mock).
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import timedelta

from dateutil import parser as date_parser


@dataclass
class Connection:
    """Une correspondance en deux segments A -> C -> B."""

    first_leg: dict
    second_leg: dict
    via_city: str
    wait_time_minutes: float
    total_price: float | None

    def as_dict(self) -> dict:
        return {
            "via_city": self.via_city,
            "wait_time_minutes": round(self.wait_time_minutes, 0),
            "total_price": self.total_price,
            "first_leg": self.first_leg,
            "second_leg": self.second_leg,
        }


def _to_dict(row) -> dict:
    return dict(row) if not isinstance(row, dict) else row


def _parse_dt(value: str):
    try:
        return date_parser.parse(value)
    except (ValueError, TypeError):
        return None


def find_direct_trips(rows, frm: str, to: str) -> list[dict]:
    """Filtre les trajets directs entre deux villes."""
    return [
        _to_dict(r)
        for r in rows
        if _to_dict(r)["departure_city"] == frm and _to_dict(r)["arrival_city"] == to
    ]


def find_connections(
    rows,
    frm: str,
    to: str,
    max_wait_hours: float = 4.0,
    min_wait_minutes: float = 10.0,
) -> list[Connection]:
    """
    Cherche les correspondances A -> C -> B parmi l'ensemble des trajets
    stockés `rows`.

    max_wait_hours : temps d'attente maximum toléré à l'étape intermédiaire.
    min_wait_minutes : temps minimum pour raisonnablement changer de
    véhicule (évite de proposer des correspondances physiquement impossibles).
    """
    data = [_to_dict(r) for r in rows]

    legs_from_frm = [r for r in data if r["departure_city"] == frm and r["arrival_city"] != to]
    legs_to_dest = [r for r in data if r["arrival_city"] == to and r["departure_city"] != frm]

    connections: list[Connection] = []
    for leg1 in legs_from_frm:
        via = leg1["arrival_city"]
        arrival1 = _parse_dt(leg1.get("arrival_datetime") or "")
        if arrival1 is None:
            continue

        candidates = [leg2 for leg2 in legs_to_dest if leg2["departure_city"] == via]
        for leg2 in candidates:
            departure2 = _parse_dt(leg2.get("departure_datetime") or "")
            if departure2 is None:
                continue

            wait = (departure2 - arrival1).total_seconds() / 60
            if min_wait_minutes <= wait <= max_wait_hours * 60:
                price1 = leg1.get("price") or 0
                price2 = leg2.get("price") or 0
                connections.append(
                    Connection(
                        first_leg=leg1,
                        second_leg=leg2,
                        via_city=via,
                        wait_time_minutes=wait,
                        total_price=round(price1 + price2, 2)
                        if leg1.get("price") is not None and leg2.get("price") is not None
                        else None,
                    )
                )

    connections.sort(key=lambda c: (c.total_price or float("inf"), c.wait_time_minutes))
    return connections
