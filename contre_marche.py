"""Le modèle fait-il mieux que les bookmakers ? (lit backtest.csv, hors échantillon)"""
import numpy as np, pandas as pd
from scipy.optimize import minimize_scalar
from modele import ICI, COTES
T0 = pd.read_csv(f'{ICI}/backtest.csv', dtype={'saison': str}); T = T0.dropna(subset=COTES)
print(f'{len(T)} matchs avec cotes sur {len(T0)}')
r = T.res.to_numpy(); n = np.arange(len(T)); P = T[['p1','pN','p2']].to_numpy()
imp = lambda c: (lambda q: q/q.sum(1, keepdims=True))(1/T[c].to_numpy())
av, cl = imp(['AvgH','AvgD','AvgA']), imp(['AvgCH','AvgCD','AvgCA'])
ll = lambda q: -np.log(q[n, r])
print(f'logloss : modèle {ll(P).mean():.4f} | bookmakers avant match {ll(av).mean():.4f} | clôture {ll(cl).mean():.4f}')
e = ll(P)-ll(av); print(f'écart modèle - bookmakers : {e.mean():+.4f} ± {1.96*e.std()/len(e)**.5:.4f}')
print('marge moyenne bookmaker : %.1f%%' % (100*((1/T[["AvgH","AvgD","AvgA"]]).sum(axis=1).mean()-1)))
def mix(w): q = P**w*av**(1-w); return ll(q/q.sum(1, keepdims=True)).mean()
o = minimize_scalar(mix, bounds=(-.5, 1), method='bounded'); print(f'poids optimal du modèle dans un mélange : {o.x:.2f} (logloss {o.fun:.4f})')
rng = np.random.default_rng(0)
print('\nSimulation, mise fixe de 1 quand proba x cote - 1 > seuil')
for nom, cols in [('cote moyenne', COTES[:3]), ('meilleure cote', COTES[3:6])]:
    O = T[cols].to_numpy(); EV = P*O-1; G = np.where(np.arange(3)==r[:,None], O-1, -1)
    x = G.ravel(); print(f'  {nom:14} tout parier      n={len(x):5} rendement {x.mean():+.1%}')
    for s in (0, .05, .1, .2):
        x = G[EV > s]; b = rng.choice(x, (2000, len(x))).mean(1)
        print(f'  {nom:14} seuil {s:4.0%}       n={len(x):5} rendement {x.mean():+.1%}  IC95 [{np.quantile(b,.025):+.1%} ; {np.quantile(b,.975):+.1%}]  annoncé {EV[EV>s].mean():+.1%}')
