"""Les xG améliorent-ils le modèle ? Réglage sur 2023-24, verdict sur les saisons suivantes."""
import itertools, os
from multiprocessing import Pool
import numpy as np, pandas as pd
from backtest import rouler, ll
from modele import *
LIGUES = GRANDS  # étude faite sur les 5 grands championnats
P3, B3 = ['p1','pN','p2'], ['AvgH','AvgD','AvgA']
TEST = ['2425','2526','2627']
def tache(l, saisons, g, reel):
    d = ajouter_xg(charger(l), l, reel)
    return rouler(d, saisons, demi_vie=g[0], ridge=g[1], promu=.3, alpha=g[2], alpha_tirs=g[3]).assign(ligue=l)
if __name__ == '__main__':
    print('valeur tir cadré / non cadré : %.3f / %.3f' % tuple(_c := __import__('modele')._coefs_tirs()))
    G = list(itertools.product([180, 270, 365, 540], [2, 4], [1, .6, .4, .2, 0], [.6]))  # .6 : réglé auparavant sur 2023-24
    with Pool(max(1, os.cpu_count()-1)) as pool:
        res = pool.starmap(tache, [(l, ['2324'], g, True) for g in G for l in LIGUES], chunksize=1)
        k = len(LIGUES); N = []
        for i, g in enumerate(G):
            R = pd.concat(res[i*k:(i+1)*k]); N.append((ll(R[P3], R.res.to_numpy()), *g))
        for al in (1, .6, .4, .2, 0): print('2023-24 poids buts %.1f : %.4f demi_vie=%s ridge=%s' % (al, *min(n for n in N if n[3]==al)[:3]))
        best = min(N)[1:]; print('réglage retenu', best)
        V = {'buts seuls': ((180, 2, 1, 1), False), 'avec xG tirs': ((180, 2, .6, .6), False), 'avec xG tirs+réels': (best, True)}
        J = pool.starmap(tache, [(l, TEST, *v) for v in V.values() for l in LIGUES], chunksize=1)
    T = {n: pd.concat(J[i*k:(i+1)*k]).reset_index(drop=True) for i, n in enumerate(V)}
    for n, t in T.items(): t.to_pickle(f'{ICI}/xg_{list(T).index(n)}.pkl')
    ref = T['buts seuls']; r = ref.res.to_numpy(); m = np.arange(len(r))
    assert all((t.res == ref.res).all() for t in T.values())
    q = 1/ref[B3].to_numpy(); q /= q.sum(1, keepdims=True); mk = -np.log(q[m, r])
    L = {n: -np.log(t[P3].to_numpy()[m, r]) for n, t in T.items()}
    for s in [*TEST, 'TOTAL']:
        z = (ref.saison == s).to_numpy() if s != 'TOTAL' else np.ones(len(r), bool)
        print(f'{s:6} n={z.sum():4}', ' | '.join(f'{n} {v[z].mean():.4f}' for n, v in L.items()), f'| bookmakers {mk[z].mean():.4f}')
    ic = lambda e: f'{e.mean():+.4f} ± {1.96*e.std()/len(e)**.5:.4f}'
    x = L['avec xG tirs+réels']
    print('gain xG vs buts seuls :', ic(x-L['buts seuls'])); print('reste vs bookmakers  :', ic(x-mk))
    print('xG réels vs xG tirs :', ic(x-L['avec xG tirs']))
