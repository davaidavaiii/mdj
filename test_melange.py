"""Ajouter Elo / forme / confrontations au modèle xG (sans cotes). Appris sur les saisons passées, jugé sur la suivante."""
from multiprocessing import Pool
import numpy as np, pandas as pd
from etude import variables, logit, proba, VAR
from modele import *
LIGUES = GRANDS  # étude faite sur les 5 grands championnats
def tache(l):
    d = ajouter_xg(charger(l), l); R = []
    for s in ('2324','2425','2526','2627'):
        eq, pr = contexte(d, s)
        for w, g in d[d.saison==s].groupby(d.date.dt.to_period('W')):
            m = DixonColes().fit(d, w.start_time, eq, pr)
            for r in g.itertuples(): p = m.predire(r.dom, r.ext); R.append((l, s, r.dom, r.ext, p['1'], p['N'], p['2'], 0 if r.hg>r.ag else 1 if r.hg==r.ag else 2))
    R = pd.DataFrame(R, columns=['l','s','HomeTeam','AwayTeam','p0','p1','p2','y'])
    return R.merge(variables(l)[['l','s','HomeTeam','AwayTeam',*VAR]], on=['l','s','HomeTeam','AwayTeam'], how='left', validate='one_to_one')
if __name__ == '__main__':
    with Pool(3) as P: D = pd.concat(P.map(tache, LIGUES), ignore_index=True)
    off = np.log(D[['p0','p1','p2']].to_numpy()); y = D.y.to_numpy(); s = D.s.to_numpy(); te = s > '2324'
    L = lambda p, k: -np.log(p[np.arange(len(p)), y[k]]); b = L(np.exp(off[te]), te); print('modèle xG %.4f' % b.mean())
    for v in [[], ['elo'], ['h2h'], ['forme5'], ['repos'], ['elo','tirs10'], VAR]:
        X = np.c_[np.ones(len(D)), (D[v]/D[v].std()).to_numpy()] if v else np.ones((len(D),1)); e = np.concatenate([L(proba(X[s==t], logit(X[s<t], y[s<t], off[s<t]), off[s==t]), s==t)-L(np.exp(off[s==t]), s==t) for t in ('2425','2526','2627')])
        print(f'  + {",".join(v) or "recalage":45} {b.mean()+e.mean():.4f}  {e.mean():+.4f} ± {1.96*e.std()/len(e)**.5:.4f}')
