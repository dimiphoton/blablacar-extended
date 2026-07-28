"""
Webapp Streamlit — recherche de trajets directs et de correspondances
multi-segments à partir des données stockées localement.

Lancement :
    streamlit run app/app.py

Les données proviennent de data/trips.db, alimentée par
scripts/collect_trips.py (mode API réelle ou --mock).
"""

from __future__ import annotations

import sys
from pathlib import Path

import pandas as pd
import streamlit as st

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from src.matching import find_connections, find_direct_trips  # noqa: E402
from src.storage import fetch_all_trips, init_db  # noqa: E402

DB_PATH = "data/trips.db"

st.set_page_config(page_title="Correspondances covoiturage", page_icon="🚗")
st.title("🚗 Recherche de correspondances covoiturage")
st.caption(
    "Trouve un trajet direct ou une correspondance en deux segments "
    "(A → C → B) à partir des trajets collectés localement."
)

init_db(DB_PATH)
all_trips = fetch_all_trips(DB_PATH)

if not all_trips:
    st.warning(
        "Aucune donnée en base. Lance d'abord un script de collecte, "
        "par exemple :\n\n"
        "`python scripts/collect_trips.py --mock --cities Paris Lyon Grenoble`"
    )
    st.stop()

cities = sorted({r["departure_city"] for r in all_trips} | {r["arrival_city"] for r in all_trips})

col1, col2 = st.columns(2)
with col1:
    frm = st.selectbox("Ville de départ", cities, index=0)
with col2:
    to_options = [c for c in cities if c != frm] or cities
    to = st.selectbox("Ville d'arrivée", to_options, index=0)

max_wait = st.slider("Attente maximum à la correspondance (heures)", 1, 8, 4)

if st.button("Chercher", type="primary"):
    if frm == to:
        st.error("Choisis deux villes différentes.")
        st.stop()

    direct = find_direct_trips(all_trips, frm, to)
    st.subheader(f"Trajets directs {frm} → {to}")
    if direct:
        st.dataframe(pd.DataFrame(direct)[
            ["departure_datetime", "arrival_datetime", "price", "seats_available", "driver_name"]
        ])
    else:
        st.info("Aucun trajet direct trouvé.")

    connections = find_connections(all_trips, frm, to, max_wait_hours=max_wait)
    st.subheader(f"Correspondances {frm} → ... → {to}")
    if not connections:
        st.info("Aucune correspondance trouvée avec ces critères.")
    else:
        for conn in connections:
            d = conn.as_dict()
            with st.container(border=True):
                st.markdown(f"**Via {d['via_city']}** — attente ≈ {d['wait_time_minutes']:.0f} min")
                c1, c2 = st.columns(2)
                c1.write(
                    f"{frm} → {d['via_city']}\n\n"
                    f"Départ : {d['first_leg']['departure_datetime']}\n\n"
                    f"Prix : {d['first_leg'].get('price', '?')} €"
                )
                c2.write(
                    f"{d['via_city']} → {to}\n\n"
                    f"Départ : {d['second_leg']['departure_datetime']}\n\n"
                    f"Prix : {d['second_leg'].get('price', '?')} €"
                )
                if d["total_price"] is not None:
                    st.caption(f"Prix total estimé : {d['total_price']} €")
