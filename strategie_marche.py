"""Parier quand la meilleure cote dépasse le consensus du marché (sans le modèle). 5 saisons."""
import numpy as np, pandas as pd
from scipy.optimize import brentq
from modele import *
LIGUES = GRANDS  # étude faite sur les 5 grands championnats
d = pd.concat([charger(l).assign(ligue=l) for l in LIGUES]).dropna(subset=COTES)
q = 1/d[['AvgH','AvgD','AvgA']].to_numpy(); prop = q/q.sum(1, keepdims=True)
puis = np.array([x**brentq(lambda k: (x**k).sum()-1, .5, 5) for x in q])  # corrige le biais favori/outsider
O = d[['MaxH','MaxD','MaxA']].to_numpy(); C = d[['AvgCH','AvgCD','AvgCA']].to_numpy()
r = np.where(d.hg>d.ag, 0, np.where(d.hg==d.ag, 1, 2)); W = np.arange(3) == r[:,None]
m = np.arange(len(d)); G = np.where(W, O-1, -1.); rng = np.random.default_rng(0)
S = np.repeat(d.saison.to_numpy()[:,None], 3, 1)
for nom, p in (('proportionnel', prop), ('puissance', puis)):
    print(nom, 'logloss %.4f' % -np.log(p[m, r]).mean()); EV = p*O-1
    for s in (0, .01, .02, .03, .05, .08):
        k = EV > s; x = G[k]
        if len(x) < 30: continue
        b = rng.choice(x, (2000, len(x))).mean(1)
        print(f'  seuil {s:3.0%} n={len(x):5} rendement {x.mean():+6.1%} IC95 [{np.quantile(b,.025):+.1%};{np.quantile(b,.975):+.1%}] cote moy {O[k].mean():.1f} | ' + ' '.join(f'{a}:{G[k&(S==a)].mean():+.0%}({(k&(S==a)).sum()})' for a in sorted(d.saison.unique())))
print('cotes <2.5, puissance, seuil 0-2% :')
for s in (0,.02): k=(puis*O-1>s)&(O<2.5); x=G[k]; b=rng.choice(x,(2000,len(x))).mean(1); print(s,len(x),'%+.1f%%'%(100*x.mean()),np.quantile(b,[.025,.975]).round(3))
