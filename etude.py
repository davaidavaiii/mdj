"""15 saisons, 5 ligues. (1) La piste « cotes < 2,5 » trouvée sur 2022-27 tient-elle sur 2012-22 ?
(2) Forme, confrontations directes, repos, tirs... ajoutent-ils quelque chose aux cotes ?"""
import glob, os, sys
from collections import defaultdict, deque
from multiprocessing import Pool
import numpy as np, pandas as pd
from scipy.optimize import brentq, minimize
from modele import ICI, GRANDS as LIGUES
def lire(l):
    T = []
    for f in sorted(glob.glob(f'{ICI}/histo/*_{l}.csv')+glob.glob(f'{ICI}/fdco/[0-9]*_{l}.csv')):
        x = pd.read_csv(f, encoding='utf-8-sig', encoding_errors='replace').dropna(subset=['HomeTeam','FTHG'])
        if 'BbAvH' in x: x = x.rename(columns={f'Bb{a}{r}': f'{b}{r}' for a, b in (('Mx','Max'),('Av','Avg')) for r in 'HDA'})
        x = x.reindex(columns=['Date','HomeTeam','AwayTeam','FTHG','FTAG','HST','AST','AvgH','AvgD','AvgA','MaxH','MaxD','MaxA']); x['s'] = os.path.basename(f)[:4]; T.append(x)
    d = pd.concat(T); d['Date'] = pd.to_datetime(d.Date, format='mixed', dayfirst=True); d['l'] = l
    return d.sort_values('Date', kind='stable').reset_index(drop=True)
moy = lambda q, n: float(np.mean(list(q)[-n:])) if q else 0.
def variables(l):
    """Tout est calculé avec les seuls matchs antérieurs."""
    d = lire(l); R = []; elo = defaultdict(lambda: 1450.); last = {}
    H = defaultdict(lambda: deque(maxlen=20)); B = defaultdict(lambda: deque(maxlen=20)); T = defaultdict(lambda: deque(maxlen=20))
    HD = defaultdict(lambda: deque(maxlen=10)); AE = defaultdict(lambda: deque(maxlen=10)); K = defaultdict(lambda: deque(maxlen=6))
    for r in d.itertuples():
        h, a = r.HomeTeam, r.AwayTeam; k = K[frozenset((h, a))]; j = lambda e: min((r.Date-last[e]).days, 14) if e in last else 14
        R.append(dict(elo=(elo[h]-elo[a])/100, forme5=moy(H[h],5)-moy(H[a],5), buts10=moy(B[h],10)-moy(B[a],10), tirs10=moy(T[h],10)-moy(T[a],10),
            terrain=moy(HD[h],10)-moy(AE[a],10), h2h=moy([v if e == h else -v for e, v in k],6), h2h_n=len(k), repos=(j(h)-j(a))/7))
        g = r.FTHG-r.FTAG; p = 1/(1+10**(-(elo[h]+65-elo[a])/400)); z = 20*(1+min(abs(g),4)/4)*((g>0)+.5*(g==0)-p); elo[h] += z; elo[a] -= z
        ph, pa = 3*(g>0)+(g==0), 3*(g<0)+(g==0); H[h].append(ph); H[a].append(pa); B[h].append(g); B[a].append(-g); HD[h].append(g); AE[a].append(-g)
        t = r.HST-r.AST if r.HST == r.HST and r.AST == r.AST else 0; T[h].append(t); T[a].append(-t); K[frozenset((h,a))].append((h, g)); last[h] = last[a] = r.Date
    return pd.concat([d, pd.DataFrame(R)], axis=1)
def juste(O):
    return np.array([(1/o)**brentq(lambda k: ((1/o)**k).sum()-1, .3, 6) for o in O])
def logit(X, y, off, lam=20.):
    """Multinomiale (nul = référence) ajoutée aux log-probabilités `off`."""
    n, k = X.shape
    def f(b):
        W = b.reshape(k, 2); Z = off.copy(); Z[:,0] += X@W[:,0]; Z[:,2] += X@W[:,1]; Z -= Z.max(1, keepdims=True); P = np.exp(Z); P /= P.sum(1, keepdims=True)
        G = np.c_[X.T@(P[:,0]-(y==0)), X.T@(P[:,2]-(y==2))] + lam*W
        return -np.log(P[np.arange(n), y]).sum()+lam/2*(W**2).sum(), G.ravel()
    return minimize(f, np.zeros(2*k), jac=True, method='L-BFGS-B').x.reshape(k, 2)
def proba(X, W, off):
    Z = off.copy(); Z[:,0] += X@W[:,0]; Z[:,2] += X@W[:,1]; P = np.exp(Z-Z.max(1, keepdims=True)); return P/P.sum(1, keepdims=True)
def evaluer(a):
    nom, cols, marche = a; D = DONNEES; X = np.c_[np.ones(len(D)), (D[cols]/D[cols].std()).to_numpy()] if cols else np.ones((len(D),1))
    y = D.y.to_numpy(); off = np.log(D[['q0','q1','q2']].to_numpy()) if marche else np.zeros((len(D),3)); out = np.full((len(D),3), np.nan); s = D.s.to_numpy()
    for t in sorted(set(s)):
        if t < '1617': continue
        tr, te = s < t, s == t; out[te] = proba(X[te], logit(X[tr], y[tr], off[tr]), off[te])
    return nom, out
def boost(_):
    from sklearn.ensemble import HistGradientBoostingClassifier as G
    D = DONNEES; X = D[['q0','q1','q2',*VAR]].to_numpy(); y = D.y.to_numpy(); s = D.s.to_numpy(); out = np.full((len(D),3), np.nan)
    for t in sorted(set(s)):
        if t < '1617': continue
        out[s==t] = G(max_iter=80, learning_rate=.04, max_leaf_nodes=8, min_samples_leaf=150, l2_regularization=10).fit(X[s<t], y[s<t]).predict_proba(X[s==t])
    return 'cotes + tout, IA (boosting)', out
VAR = ['elo','forme5','buts10','tirs10','terrain','h2h','repos']
if __name__ == '__main__':
    os.environ['OMP_NUM_THREADS'] = '1'
    with Pool(3) as P: D = pd.concat(P.map(variables, LIGUES), ignore_index=True)
    c = ['AvgH','AvgD','AvgA','MaxH','MaxD','MaxA']; D = D[D[c].notna().all(axis=1) & (D[c] > 1).all(axis=1)].reset_index(drop=True)
    D[['q0','q1','q2']] = juste(D[c[:3]].to_numpy()); D['y'] = np.where(D.FTHG>D.FTAG, 0, np.where(D.FTHG==D.FTAG, 1, 2)); DONNEES = D
    print(len(D), 'matchs', D.s.min(), D.s.max())
    q, O, y, s = D[['q0','q1','q2']].to_numpy(), D[c[3:]].to_numpy(), D.y.to_numpy(), D.s.to_numpy(); S3 = np.repeat(s[:,None],3,1)
    G = np.where(np.arange(3)==y[:,None], O-1, -1.); ic = lambda x: f'n={len(x):5} {100*x.mean():+5.1f}% ± {196*x.std()/max(len(x),1)**.5:.1f}'
    print('\n(1) règle du prix juste, meilleure cote'); EV = q*O-1
    for nom, k in (('toutes cotes', EV>0), ('cote < 2,5', (EV>0)&(O<2.5)), ('cote >= 2,5', (EV>0)&(O>=2.5)), ('cote < 2,5 et écart > 2%', (EV>.02)&(O<2.5))):
        print(f'  {nom:26} 2012-22 {ic(G[k&(S3<"2223")])}   2022-27 {ic(G[k&(S3>="2223")])}')
    k = (EV>0)&(O<2.5); print('  cote < 2,5 par saison :', ' '.join(f'{t}:{100*G[k&(S3==t)].mean():+.1f}%({(k&(S3==t)).sum()})' for t in sorted(set(s))))
    J = [('équipe à domicile seul', [], False), *[(f'{v} seul', [v], False) for v in VAR], ('tout sauf cotes', VAR, False), ('tout sauf cotes et h2h', [v for v in VAR if v != 'h2h'], False),
         ('cotes recalibrées', [], True), *[(f'cotes + {v}', [v], True) for v in VAR], ('cotes + tout', VAR, True)]
    with Pool(3) as P: b = P.apply_async(boost, (0,)); R = dict(P.map(evaluer, J)); nb, ob = b.get(); R[nb] = ob
    te = s >= '1617'; n = np.arange(te.sum()); yt = y[te]; L = lambda p: -np.log(p[te][n, yt]); base = L(q)
    print(f'\n(2) {te.sum()} matchs testés (2016-27). Cotes seules : {base.mean():.4f}, favori correct {(q[te].argmax(1)==yt).mean():.1%}')
    for nom, p in R.items():
        e = L(p)-base; x = p[te]*O[te]-1 > .02; print(f'  {nom:28} {L(p).mean():.4f}  écart aux cotes {e.mean():+.4f} ± {1.96*e.std()/len(e)**.5:.4f}  favori {(p[te].argmax(1)==yt).mean():.1%}' + (f'  paris>2% {ic(G[te][x])}' if 'cotes' in nom[:5] else ''))
