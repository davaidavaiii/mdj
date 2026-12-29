"""Cotes des bookmakers français (the-odds-api.com, offre gratuite de 500 crédits/mois).
Clé lue dans la variable ODDS_API_KEY ; sans clé, le site utilise football-data.co.uk.
Coût : 2 crédits par championnat et par passage (régions eu + fr), demandés seulement si un match approche."""
import difflib, json, os, re, unicodedata, urllib.error, urllib.parse, urllib.request
import numpy as np, pandas as pd
from scipy.optimize import linear_sum_assignment
SPORT = {'F1':'soccer_france_ligue_one','E0':'soccer_epl','SP1':'soccer_spain_la_liga','D1':'soccer_germany_bundesliga','I1':'soccer_italy_serie_a'}
MIN_BOOKS = 5  # nombre minimal de bookmakers européens pour calculer un prix juste

def demander(ligue):
    q = urllib.parse.urlencode(dict(apiKey=os.environ['ODDS_API_KEY'], regions='eu,fr', markets='h2h', oddsFormat='decimal'))
    try:
        with urllib.request.urlopen(f'https://api.the-odds-api.com/v4/sports/{SPORT[ligue]}/odds?{q}', timeout=30) as r:
            print(f'cotes {ligue} : crédits restants', r.headers.get('x-requests-remaining')); return json.load(r)
    except urllib.error.HTTPError as e: print(f'cotes {ligue} indisponibles (HTTP {e.code})')   # ne jamais afficher l'adresse : elle contient la clé
    except (urllib.error.URLError, TimeoutError, ValueError) as e: print(f'cotes {ligue} indisponibles ({type(e).__name__})')
    return []

VIDE = {'fc','cf','ac','as','sc','sv','rc','rcd','cd','ca','ud','us','ss','ssc','ogc','aj','es','afc','bc','cfc','vfb','vfl','tsg','fsv','losc','osc','club','de','calcio','and','the'}
def norme(n):
    n = unicodedata.normalize('NFKD', n).encode('ascii', 'ignore').decode().lower()
    m = [t for t in re.findall(r'[a-z]+', n) if t not in VIDE]; return ' '.join(m) or n.lower()
def proche(a, b):
    a, b = norme(a), norme(b)
    if a == b: return 1.
    A, B = set(a.split()), set(b.split()); inclus = .9 if A <= B or B <= A else 0
    return max(difflib.SequenceMatcher(None, a, b).ratio(), inclus)
def relier(noms, equipes):
    """noms de l'API -> noms football-data. equipes : {football-data: nom complet openfootball}."""
    noms, E = sorted(noms), sorted(equipes); S = np.array([[max(proche(n, e), proche(n, equipes[e])) for e in E] for n in noms])
    if not noms: return {}
    i, k = linear_sum_assignment(-S); ok = {noms[x]: E[y] for x, y in zip(i, k) if S[x, y] >= .6}
    for n in noms:
        if n not in ok: print('équipe non reconnue, match ignoré :', n)
    return ok

def lire(ligue, equipes, now):
    """{(dom, ext): dict(moy, fr=[(cote, book)]*3, envoi)} pour les matchs pas encore commencés."""
    ev = demander(ligue); nom = relier({n for e in ev for n in (e['home_team'], e['away_team'])}, equipes); out = {}
    for e in ev:
        t = pd.Timestamp(e['commence_time']).tz_convert('Europe/Paris'); d, x = nom.get(e['home_team']), nom.get(e['away_team'])
        if t <= now or not d or not x: continue
        eu, fr = [], []
        for b in e['bookmakers']:
            for m in b['markets']:
                if m['key'] != 'h2h': continue
                p = {o['name']: float(o['price']) for o in m['outcomes']}; c = [p.get(e['home_team']), p.get('Draw'), p.get(e['away_team'])]
                if None in c or min(c) <= 1: continue
                (fr if b['key'].endswith('_fr') else eu).append((c, b['title'].replace(' (FR)', '')))
        if len(eu) < MIN_BOOKS: continue
        out[d, x] = dict(moy=[float(np.mean([c[i] for c, _ in eu])) for i in range(3)], fr=[max((c[i], b) for c, b in fr) for i in range(3)] if fr else None, envoi=t)
    return out
