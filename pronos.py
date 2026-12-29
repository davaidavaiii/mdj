"""Probabilités des prochains matchs.
  python3 pronos.py --jours 7                      toutes les ligues
  python3 pronos.py --ligue F1 --jours 10          une ligue (F1 E0 SP1 D1 I1)
  python3 pronos.py --ligue F1 --match Lens "Paris SG" --cotes 3.8 3.7 1.95"""
import argparse, json
import numpy as np, pandas as pd
from scipy.optimize import linear_sum_assignment
from modele import *

def calendrier(ligue, d):
    """Calendrier openfootball, noms d'équipes traduits en comparant les résultats communs."""
    m = json.load(open(f'{ICI}/data/2026-27_{LIGUES[ligue]}.json'))['matches']
    c = pd.DataFrame([(x['date'], x['team1'], x['team2'], x.get('time'), *( (x.get('score') if isinstance(x.get('score'), list) else (x.get('score') or {}).get('ft')) or (np.nan, np.nan))) for x in m], columns=['date','dom','ext','heure','hg','ag'])
    c['date'] = pd.to_datetime(c.date)
    j = d[d.saison == '2627']; A, B = sorted(set(c.dom)), sorted(set(j.dom) | set(j.ext))
    cle = lambda t, e: {(x.date, 'D', x.hg, x.ag) for x in t[t.dom==e].itertuples() if x.hg==x.hg} | {(x.date, 'E', x.hg, x.ag) for x in t[t.ext==e].itertuples() if x.hg==x.hg}
    KA, KB = [cle(c, a) for a in A], [cle(j, b) for b in B]
    S = np.array([[len(p & q) for q in KB] for p in KA]); i, k = linear_sum_assignment(-S)
    assert len(A) == len(B) and (S[i, k] >= 2).all(), f'noms ambigus en {ligue}'
    nom = {A[x]: B[y] for x, y in zip(i, k)}
    c['dom'], c['ext'] = c.dom.map(nom), c.ext.map(nom)
    joues = set(zip(j.dom, j.ext))
    return c[[(x.dom, x.ext) not in joues for x in c.itertuples()]], nom

if __name__ == '__main__':
    a = argparse.ArgumentParser(); a.add_argument('--ligue', choices=LIGUES); a.add_argument('--jours', type=int, default=7)
    a.add_argument('--match', nargs=2); a.add_argument('--cotes', nargs=3, type=float); a.add_argument('--noms', action='store_true'); a = a.parse_args()
    if a.match and not a.ligue: raise SystemExit('--match demande aussi --ligue')
    auj = pd.Timestamp.now().normalize()
    for l in ([a.ligue] if a.ligue else LIGUES):
        d = ajouter_xg(charger(l), l); eq, pr = contexte(d, '2627'); m = DixonColes().fit(d, auj, eq, pr)
        if a.match:
            for e in a.match:
                if e not in eq: raise SystemExit(f'{e!r} inconnu. Équipes : {", ".join(sorted(eq))}')
            p = m.predire(*a.match); q = np.array([p['1'], p['N'], p['2']])
            print(f"{a.match[0]} - {a.match[1]} | +2.5 buts {p['+2.5']:.0%} | les deux marquent {p['BTTS']:.0%} | score le plus probable {p['score']}")
            print('modèle       1 {:.1%}  N {:.1%}  2 {:.1%}'.format(*q))
            if a.cotes:
                o = np.array(a.cotes); b = (1/o)/(1/o).sum()
                print('bookmaker    1 {:.1%}  N {:.1%}  2 {:.1%}  (marge {:.1%})'.format(*b, (1/o).sum()-1))
                print('Historiquement, le bookmaker est plus juste que le modèle : un écart signale en général une erreur du modèle.')
            continue
        c, nom = calendrier(l, d)
        if a.noms: print(l, nom)
        c = c[(c.date >= auj) & (c.date < auj + pd.Timedelta(days=a.jours))].sort_values('date')
        print(f'\n{l}  (résultats connus jusqu\'au {d.date.max():%d/%m/%Y})')
        for x in c.itertuples():
            p = m.predire(x.dom, x.ext)
            print(f"{x.date:%d/%m} {x.dom:>16} - {x.ext:<16} 1 {p['1']:4.0%}  N {p['N']:4.0%}  2 {p['2']:4.0%} | +2.5 {p['+2.5']:4.0%} | {p['score']}")
