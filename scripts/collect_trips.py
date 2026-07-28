"""
Script d'expérimentation : collecte des trajets test et les stocke en SQLite.

Deux modes :
  - mode API réelle : interroge BlaBlaCar-Client-Api pour une paire de
    villes (nécessite BLABLACAR_API_KEY dans .env).
  - mode --mock : génère des trajets synthétiques plausibles, utile pour
    développer/tester le pipeline (stockage + logique de correspondances)
    sans dépendre d'un accès API.

Exemples :
    python scripts/collect_trips.py --from Paris --to Lyon
    python scripts/collect_trips.py --mock --cities Paris Lyon Marseille Grenoble
"""

from __future__ import annotations

import argparse
import random
import sys
from datetime import datetime, timedelta
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from src.storage import Trip, save_trips  # noqa: E402


def collect_from_api(frm: str, to: str) -> list[Trip]:
    """Interroge l'API BlaBlaCar réelle et normalise le résultat en Trip."""
    from src.blablacar_client import search_trips

    result = search_trips(frm=frm, to=to)
    trips: list[Trip] = []
    for t in result.trips:
        trips.append(
            Trip(
                permanent_id=getattr(t, "permanent_id", None),
                departure_city=frm,
                arrival_city=to,
                departure_datetime=getattr(t, "departure_date", ""),
                arrival_datetime=getattr(t, "arrival_date", None),
                price=_safe_price(t),
                currency=getattr(t, "currency", None),
                seats_available=getattr(t, "seats", None),
                driver_name=(getattr(t, "driver", {}) or {}).get("display_name")
                if hasattr(t, "driver")
                else None,
            )
        )
    return trips


def _safe_price(trip) -> float | None:
    price = getattr(trip, "price", None)
    if isinstance(price, dict):
        return price.get("amount")
    return price


def generate_mock_trips(cities: list[str], n_per_pair: int = 3) -> list[Trip]:
    """
    Génère des trajets synthétiques entre chaque paire de villes voisines
    dans la liste (A->B, B->C, ...) plus quelques trajets directs A->C,
    afin de pouvoir tester la recherche de correspondances multi-segments.
    """
    trips: list[Trip] = []
    base_date = datetime.now() + timedelta(days=1)

    pairs = list(zip(cities, cities[1:]))  # trajets "segment" consécutifs
    if len(cities) >= 3:
        pairs.append((cities[0], cities[-1]))  # un direct A->C, souvent rare/cher

    trip_id = 1000
    for frm, to in pairs:
        for _ in range(n_per_pair):
            departure = base_date + timedelta(
                hours=random.randint(6, 20), minutes=random.choice([0, 15, 30, 45])
            )
            trips.append(
                Trip(
                    permanent_id=f"mock-{trip_id}",
                    departure_city=frm,
                    arrival_city=to,
                    departure_datetime=departure.isoformat(),
                    arrival_datetime=(
                        departure + timedelta(hours=random.randint(1, 4))
                    ).isoformat(),
                    price=round(random.uniform(8, 35), 2),
                    currency="EUR",
                    seats_available=random.randint(1, 4),
                    driver_name=f"Conducteur {trip_id}",
                )
            )
            trip_id += 1
    return trips


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--from", dest="frm", help="Ville de départ (mode API)")
    parser.add_argument("--to", dest="to", help="Ville d'arrivée (mode API)")
    parser.add_argument(
        "--mock", action="store_true", help="Générer des données de test sans API"
    )
    parser.add_argument(
        "--cities",
        nargs="+",
        default=["Paris", "Lyon", "Grenoble"],
        help="Villes à utiliser en mode --mock (dans l'ordre du trajet)",
    )
    parser.add_argument(
        "--db", default="data/trips.db", help="Chemin de la base SQLite"
    )
    args = parser.parse_args()

    if args.mock:
        trips = generate_mock_trips(args.cities)
    else:
        if not args.frm or not args.to:
            parser.error("--from et --to sont requis hors mode --mock")
        trips = collect_from_api(args.frm, args.to)

    inserted = save_trips(args.db, trips)
    print(f"{len(trips)} trajet(s) traité(s), {inserted} nouveau(x) inséré(s) "
          f"dans {args.db}")


if __name__ == "__main__":
    main()
