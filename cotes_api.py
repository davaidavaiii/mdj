"""Cotes 1N2 et plus/moins de 2,5 buts, dont celles des bookmakers français (the-odds-api.com, 500 crédits/mois gratuits).
Clé lue dans ODDS_API_KEY ; sans clé, le site utilise football-data.co.uk. Coût : 2 crédits par championnat et par
jour, seulement si un match approche. Le calendrier (dates et heures) est gratuit. Tout est gardé dans cotes.json et réutilisé au passage suivant."""
import difflib, json, os, re, unicodedata, urllib.error, urllib.parse, urllib.request
import numpy as np, pandas as pd
from scipy.optimize import linear_sum_assignment
from equipes import ALIAS
SPORT = {'F1':'soccer_france_ligue_one','E0':'soccer_epl','SP1':'soccer_spain_la_liga','D1':'soccer_germany_bundesliga','I1':'soccer_italy_serie_a',
    'F2':'soccer_france_ligue_two','E1':'soccer_efl_champ','SP2':'soccer_spain_segunda_division','D2':'soccer_germany_bundesliga2','I2':'soccer_italy_serie_b','N1':'soccer_netherlands_eredivisie',
    'P1':'soccer_portugal_primeira_liga','B1':'soccer_belgium_first_div','T1':'soccer_turkey_super_league','G1':'soccer_greece_super_league','SC0':'soccer_spl'}
FR = ['winamax_fr','betclic_fr','unibet_fr','pmu_fr','netbet_fr']
EU = ['pinnacle','marathonbet','onexbet','williamhill','betsson']  # référence ; 10 bookmakers = le prix d'une seule région
MIN_BOOKS = 3
CACHE = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'cotes.json')

def demander(ligue, quoi='odds'):
    """quoi : 'odds' (2 crédits) ou 'events', le calendrier (gratuit)."""
    q = urllib.parse.urlencode(dict(apiKey=os.environ['ODDS_API_KEY'], **(dict(bookmakers=','.join(EU+FR), markets='h2h,totals', oddsFormat='decimal') if quoi == 'odds' else {})))
    try:
        with urllib.request.urlopen(f'https://api.the-odds-api.com/v4/sports/{SPORT[ligue]}/{quoi}?{q}', timeout=30) as r:
            if quoi == 'odds': print(f'cotes {ligue} : crédits restants', r.headers.get('x-requests-remaining'))
            return json.load(r)
    except urllib.error.HTTPError as e: print(f'{quoi} {ligue} indisponibles (HTTP {e.code})')   # ne jamais afficher l'adresse : elle contient la clé
    except (urllib.error.URLError, TimeoutError, ValueError) as e: print(f'{quoi} {ligue} indisponibles ({type(e).__name__})')
    return None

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
    fixe = {n: ALIAS[n] for n in noms if ALIAS.get(n) in equipes}
    noms, E = sorted(set(noms)-set(fixe)), sorted(set(equipes)-set(fixe.values())); S = np.array([[max(proche(n, e), proche(n, equipes[e])) for e in E] for n in noms])
    if not noms or not E: return fixe
    i, k = linear_sum_assignment(-S); ok = {noms[x]: E[y] for x, y in zip(i, k) if S[x, y] >= .6}
    for n in noms:
        if n not in ok: print('équipe non reconnue, match ignoré :', n)
    return {**ok, **fixe}

def extraire(ev, equipes):
    nom = relier({n for e in ev for n in (e['home_team'], e['away_team'])}, equipes); out = []
    moy = lambda L, n: [float(np.mean([c[i] for c, _ in L])) for i in range(n)] if len(L) >= MIN_BOOKS else None
    top = lambda L, n: [list(max((c[i], b) for c, b in L)) for i in range(n)] if L else None
    for e in ev:
        d, x = nom.get(e['home_team']), nom.get(e['away_team'])
        if not d or not x: continue
        V = {('h2h', 0): [], ('h2h', 1): [], ('totals', 0): [], ('totals', 1): []}
        for b in e['bookmakers']:
            for m in b['markets']:
                if m['key'] == 'h2h': p = {o['name']: float(o['price']) for o in m['outcomes']}; c = [p.get(e['home_team']), p.get('Draw'), p.get(e['away_team'])]
                elif m['key'] == 'totals': p = {o['name']: float(o['price']) for o in m['outcomes'] if o.get('point') == 2.5}; c = [p.get('Over'), p.get('Under')]
                else: continue
                if None in c or min(c) <= 1: continue
                V[m['key'], int(b['key'].endswith('_fr'))].append((c, b['title'].replace(' (FR)', '')))
        r = dict(dom=d, ext=x, envoi=e['commence_time'], moy=moy(V['h2h', 0], 3), fr=top(V['h2h', 1], 3), buts=moy(V['totals', 0], 2), fr_buts=top(V['totals', 1], 2))
        if r['moy']: out.append(r)
    return out

def calendrier(ligue, equipes, now):
    """[(dom, ext, coup d'envoi)] des matchs annoncés. Gratuit ; relevé gardé 20 h, et jusqu'à 7 jours si le service est en panne."""
    C = json.load(open(CACHE)) if os.path.exists(CACHE) else {}
    v = C.get('cal', {}).get(ligue); age = (now - pd.Timestamp(v['le'])).total_seconds()/3600 if v else 1e9
    if age > 20 and os.environ.get('ODDS_API_KEY'):
        ev = demander(ligue, 'events')
        if ev is not None:
            nom = relier({n for e in ev for n in (e['home_team'], e['away_team'])}, equipes); age = 0
            v = dict(le=now.isoformat(), matchs=[[nom[e['home_team']], nom[e['away_team']], e['commence_time']] for e in ev if e['home_team'] in nom and e['away_team'] in nom])
            C.setdefault('cal', {})[ligue] = v; json.dump(C, open(CACHE, 'w'), ensure_ascii=False, indent=0)
    return [(h, a, pd.Timestamp(t).tz_convert('Europe/Paris')) for h, a, t in (v['matchs'] if v and age <= 168 else [])]

def lire(ligue, equipes, now):
    """{(dom, ext): relevé} ; un relevé de moins de 20 h est réutilisé, un plus vieux ne sert que si le service est en panne."""
    C = json.load(open(CACHE)) if os.path.exists(CACHE) else {}
    v = C.get(ligue); age = (now - pd.Timestamp(v['le'])).total_seconds()/3600 if v else 1e9
    if age > 20:
        ev = demander(ligue)
        if ev is not None:
            v = C[ligue] = dict(le=now.isoformat(), matchs=extraire(ev, equipes)); json.dump(C, open(CACHE, 'w'), ensure_ascii=False, indent=0)
        elif age > 48: v = None
    return {(m['dom'], m['ext']): {**m, 'envoi': pd.Timestamp(m['envoi']).tz_convert('Europe/Paris')} for m in (v or {}).get('matchs', [])}
