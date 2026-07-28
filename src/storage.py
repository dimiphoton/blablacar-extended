"""
Stockage local des trajets collectés (SQLite).

Un trajet est stocké sous une forme "à plat", indépendante du format
exact renvoyé par le client API, afin que les scripts de collecte, le
notebook/scripts d'analyse et la webapp partagent le même schéma.
"""

from __future__ import annotations

import sqlite3
from dataclasses import dataclass, asdict
from datetime import datetime
from pathlib import Path

SCHEMA = """
CREATE TABLE IF NOT EXISTS trips (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    permanent_id TEXT,
    departure_city TEXT NOT NULL,
    arrival_city TEXT NOT NULL,
    departure_datetime TEXT NOT NULL,
    arrival_datetime TEXT,
    price REAL,
    currency TEXT,
    seats_available INTEGER,
    driver_name TEXT,
    collected_at TEXT NOT NULL,
    UNIQUE(permanent_id, departure_datetime)
);
"""


@dataclass
class Trip:
    """Représentation normalisée d'un trajet, prête à être stockée."""

    departure_city: str
    arrival_city: str
    departure_datetime: str
    permanent_id: str | None = None
    arrival_datetime: str | None = None
    price: float | None = None
    currency: str | None = None
    seats_available: int | None = None
    driver_name: str | None = None


def init_db(db_path: str | Path) -> None:
    """Crée le fichier SQLite et la table `trips` si nécessaire."""
    Path(db_path).parent.mkdir(parents=True, exist_ok=True)
    with sqlite3.connect(db_path) as conn:
        conn.execute(SCHEMA)


def save_trips(db_path: str | Path, trips: list[Trip]) -> int:
    """
    Insère une liste de trajets en base (ignore les doublons sur
    permanent_id + departure_datetime). Retourne le nombre de lignes
    effectivement insérées.
    """
    if not trips:
        return 0

    init_db(db_path)
    now = datetime.utcnow().isoformat()

    rows = [{**asdict(t), "collected_at": now} for t in trips]

    with sqlite3.connect(db_path) as conn:
        cur = conn.executemany(
            """
            INSERT OR IGNORE INTO trips (
                permanent_id, departure_city, arrival_city,
                departure_datetime, arrival_datetime, price, currency,
                seats_available, driver_name, collected_at
            ) VALUES (
                :permanent_id, :departure_city, :arrival_city,
                :departure_datetime, :arrival_datetime, :price, :currency,
                :seats_available, :driver_name, :collected_at
            )
            """,
            rows,
        )
        conn.commit()
        return cur.rowcount


def fetch_trips_from_city(db_path: str | Path, city: str) -> list[sqlite3.Row]:
    """Retourne tous les trajets au départ d'une ville donnée."""
    init_db(db_path)
    with sqlite3.connect(db_path) as conn:
        conn.row_factory = sqlite3.Row
        return conn.execute(
            "SELECT * FROM trips WHERE departure_city = ? "
            "ORDER BY departure_datetime",
            (city,),
        ).fetchall()


def fetch_all_trips(db_path: str | Path) -> list[sqlite3.Row]:
    """Retourne l'ensemble des trajets stockés."""
    init_db(db_path)
    with sqlite3.connect(db_path) as conn:
        conn.row_factory = sqlite3.Row
        return conn.execute(
            "SELECT * FROM trips ORDER BY departure_datetime"
        ).fetchall()
