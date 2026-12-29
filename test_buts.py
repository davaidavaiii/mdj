"""Plus/moins 2,5 buts et victoire : modèle xG contre bookmakers, saisons 2024-25 à 2026-27."""
import glob
from multiprocessing import Pool
import numpy as np, pandas as pd
from modele import *
LIGUES = GRANDS  # étude faite sur les 5 grands championnats
def tache(l):
    d = ajouter_xg(charger(l), l); T = []
    for f in sorted(glob.glob(f'{ICI}/fdco/[0-9]*_{l}.csv')):
        x = pd.read_csv(f, encoding='utf-8-sig', encoding_errors='replace').dropna(subset=['HomeTeam','FTHG'])
        T.append(x[['HomeTeam','AwayTeam','Avg>2.5','Avg<2.5','Max>2.5','Max<2.5']].assign(saison=os.path.basename(f)[:4]))
    d = d.merge(pd.concat(T), left_on=['saison','dom','ext'], right_on=['saison','HomeTeam','AwayTeam'], how='left'); R = []
    for s in ('2425','2526','2627'):
        eq, pr = contexte(d, s); j = d[d.saison == s]
        for w, g in j.groupby(j.date.dt.to_period('W')):
            m = DixonColes().fit(d, w.start_time, eq, pr)
            for _, r in g.iterrows():
                p = m.predire(r.dom, r.ext); R.append((p['+2.5'], p['BTTS'], r.hg+r.ag > 2, r.hg > 0 and r.ag > 0, *r[['Avg>2.5','Avg<2.5','Max>2.5','Max<2.5']]))
    return pd.DataFrame(R, columns=['p','b','y','yb','ao','au','mo','mu'])
if __name__ == '__main__':
    with Pool(3) as P: t = pd.concat(P.map(tache, LIGUES)).dropna()
    y = t.y.to_numpy(bool); yb = t.yb.to_numpy(bool); ll = lambda p, y: -np.log(np.where(y, p, 1-p)).mean()
    q = (1/t.ao)/(1/t.ao+1/t.au)
    print(len(t), '+2.5 logloss modèle %.4f bookmakers %.4f fréquence seule %.4f' % (ll(t.p,y), ll(q,y), ll(y.mean(),y)))
    print('BTTS modèle %.4f fréquence seule %.4f' % (ll(t.b,yb), ll(yb.mean(),yb)))
    print('bien classé +2.5 modèle %.3f book %.3f | BTTS %.3f' % (((t.p>.5)==y).mean(), ((q>.5)==y).mean(), ((t.b>.5)==yb).mean()))
    for n, o, u in (('moy','ao','au'),('max','mo','mu')):
        for s in (0,.05):
            a, b = t.p*t[o]-1 > s, (1-t.p)*t[u]-1 > s
            g = np.r_[np.where(y, t[o]-1, -1)[a], np.where(~y, t[u]-1, -1)[b]]; print(n, s, len(g), 'rendement %+.1f%% ± %.1f' % (100*g.mean(), 196*g.std()/len(g)**.5))
