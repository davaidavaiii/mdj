"""Test honnête : chaque match est prédit avec les seuls matchs antérieurs.
Réglages choisis sur 2023-24, puis évalués sur les saisons suivantes."""
import itertools, os
from multiprocessing import Pool
import numpy as np, pandas as pd
from modele import *
LIGUES = GRANDS  # étude faite sur les 5 grands championnats
def rouler(d, saisons, **kw):
    out = []
    for s in saisons:
        eq, pr = contexte(d, s)
        j = d[(d.saison == s) & d.hg.notna()]
        for sem, g in j.groupby(j.date.dt.to_period('W')):
            t0 = sem.start_time
            m = DixonColes(**kw).fit(d, t0, eq, pr)
            h = d[(d.date < t0) & d.hg.notna()]
            b = [(h.hg>h.ag).mean(), (h.hg==h.ag).mean(), (h.hg<h.ag).mean(), (h.hg+h.ag>2).mean()]
            for r in g.itertuples():
                p = m.predire(r.dom, r.ext)
                out.append((s, p['1'], p['N'], p['2'], p['+2.5'], *b, 0 if r.hg>r.ag else 1 if r.hg==r.ag else 2, r.hg+r.ag>2, *[getattr(r,c) for c in COTES]))
    return pd.DataFrame(out, columns=['saison','p1','pN','p2','po','b1','bN','b2','bo','res','over',*COTES])
def tache(l, saisons, g):
    return rouler(charger(l), saisons, demi_vie=g[0], ridge=g[1], promu=g[2], alpha=1, alpha_tirs=1).assign(ligue=l)
def ll(P, r): return -np.log(P.to_numpy()[np.arange(len(r)), r]).mean()
def ll2(p, o): return -np.log(np.where(o, p, 1-p)).mean()
if __name__ == '__main__':
    n = max(1, (os.cpu_count() or 2) - 1)  # laisse un cœur libre
    grille = list(itertools.product([90, 120, 180, 270, 365], [1, 2, 4], [.15, .3, .45]))
    with Pool(n) as pool:
        res = pool.starmap(tache, [(l, ['2324'], g) for g in grille for l in LIGUES], chunksize=1)
        k = len(LIGUES)
        notes = []
        for i, g in enumerate(grille):
            R = pd.concat(res[i*k:(i+1)*k]); notes.append((ll(R[['p1','pN','p2']], R.res.to_numpy()), *g))
        notes.sort(); best = notes[0]
        T = pool.starmap(tache, [(l, ['2425','2526','2627'], best[1:]) for l in LIGUES], chunksize=1)
    print('5 meilleurs réglages :', *['%.4f %s %s %s' % x for x in notes[:5]], sep='\n  ')
    print('réglage 2023-24 : perte %.4f demi_vie=%s ridge=%s promu=%s' % best)
    T = pd.concat(T); T.to_csv(f'{ICI}/backtest.csv', index=False)
    for nom, R in [*T.groupby('ligue'), *T.groupby('saison'), ('TOTAL', T)]:
        r = R.res.to_numpy(); P = R[['p1','pN','p2']]
        print(f"{nom:8} n={len(R):4} logloss 1N2 modèle {ll(P,r):.4f} / base {ll(R[['b1','bN','b2']],r):.4f} | favori correct {(P.to_numpy().argmax(1)==r).mean():.1%} (domicile toujours {(r==0).mean():.1%}) | +2.5 {ll2(R.po,R.over):.4f} / {ll2(R.bo,R.over):.4f}")
    p = T[['p1','pN','p2']].to_numpy().ravel(); y = np.eye(3)[T.res].ravel()
    c = pd.DataFrame({'p':p,'y':y}).groupby(pd.cut(p, np.arange(0,1.01,.1)), observed=True).agg(annonce=('p','mean'), reel=('y','mean'), n=('y','size'))
    print(c.round(3))
