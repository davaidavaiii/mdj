# Matchs du jour
Probabilités des matchs des 5 grands championnats, et suivi de paris fictifs. Le site est régénéré deux fois par jour par GitHub Actions.

- `modele.py` : Dixon-Coles sur buts et xG
- `generer_site.py` : crée `site/index.html` ; `suivi.py` tient `suivi.csv`
- `etude.py`, `robustesse.py`, `test_*.py`, `strategie_marche.py` : tests hors échantillon

En local : `pip install -r requirements.txt && sh maj_donnees.sh && python generer_site.py`

Le modèle prédit moins bien que les bookmakers. La règle de paris a un avantage passé faible, qui disparaît avec des cotes 3 % plus basses. Sources : football-data.co.uk, openfootball, worldfootballR_data.

Cotes des bookmakers français : ajouter une clé gratuite de the-odds-api.com dans Settings > Secrets and variables > Actions, sous le nom `ODDS_API_KEY`. Facultatif.

`etude.py` et `robustesse.py` demandent aussi les saisons 2012-13 à 2021-22 de football-data.co.uk dans `histo/` (`1213_F1.csv`, etc.).
