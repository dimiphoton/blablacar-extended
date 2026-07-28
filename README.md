# blablacar-extended

Week-end project : rendre le covoiturage longue distance plus intelligent
en proposant des **correspondances multi-segments** (ex : Paris → Lyon
puis Lyon → Grenoble) quand aucun trajet direct n'existe ou que les
trajets directs sont sous-optimaux.

Le projet repose sur la bibliothèque cliente
[BlaBlaCar-Client-Api](https://github.com/arrrlo/BlaBlaCar-Client-Api)
(package PyPI `blablacar-api`).

> **Note sur l'accès API** : le programme partenaire officiel de
> BlaBlaCar (dev.blablacar.com) n'accepte plus de nouvelles inscriptions
> à ce jour. Le projet prévoit donc un **mode mock** permettant de
> développer et tester tout le pipeline (collecte → stockage →
> correspondances → webapp) sans clé API réelle. Si vous disposez d'une
> clé, il suffit de la renseigner dans `.env` pour basculer en données
> réelles.

## Structure du projet

```
blablacar-extended/
├── data/               # Base SQLite locale des trajets collectés (non versionnée)
├── scripts/            # Scripts d'expérimentation (collecte, nettoyage, analyse)
│   └── collect_trips.py
├── src/                # Code partagé (client API, stockage, logique métier)
│   ├── blablacar_client.py
│   ├── storage.py
│   └── matching.py
├── app/                # Webapp Streamlit
│   └── app.py
├── requirements.txt
└── .env.example
```

## Installation

```bash
python -m venv .venv
source .venv/bin/activate   # Windows : .venv\Scripts\activate
pip install -r requirements.txt
```

## Configuration de l'API

```bash
cp .env.example .env
```

Renseignez `BLABLACAR_API_KEY` dans `.env` si vous disposez d'une clé.
Sans clé, utilisez le mode `--mock` décrit ci-dessous.

## Collecter des données

Mode API réelle (nécessite une clé) :

```bash
python scripts/collect_trips.py --from Paris --to Lyon
```

Mode test / mock (génère des trajets synthétiques cohérents, avec des
correspondances possibles) :

```bash
python scripts/collect_trips.py --mock --cities Paris Lyon Grenoble
```

Les trajets sont stockés dans `data/trips.db` (SQLite).

## Lancer la webapp

```bash
streamlit run app/app.py
```

La webapp permet de choisir une ville de départ et une ville
d'arrivée parmi les données collectées, et affiche :
- les trajets directs disponibles,
- les correspondances en deux segments (A → C → B), triées par prix
  total puis par temps d'attente.

## Prochaines étapes possibles

- Étendre `src/matching.py` aux correspondances à 3 segments et plus.
- Ajouter des scripts de nettoyage/analyse dans `scripts/` (statistiques
  sur les flux, villes-pivots les plus fréquentes, etc.).
- Ajouter des tests unitaires sur la logique de correspondances.
- Basculer le stockage vers une base plus robuste si le volume de
  données augmente (Postgres, DuckDB…).
