"""Modèle de Dixon-Coles : buts de Poisson, force d'attaque/défense par équipe,
avantage du terrain, matchs récents pondérés plus fort, correction des petits scores."""
import json, glob, os
import numpy as np, pandas as pd
from scipy.optimize import minimize, minimize_scalar
from scipy.stats import poisson

ICI = os.path.dirname(os.path.abspath(__file__))
# code football-data : calendrier openfootball (None : pas de calendrier complet)
GRANDS = {'F1': 'fr.1', 'E0': 'en.1', 'SP1': 'es.1', 'D1': 'de.1', 'I1': 'it.1'}
LIGUES = {**GRANDS, 'F2': None, 'E1': 'en.2', 'SP2': None, 'D2': None, 'I2': None, 'N1': 'nl.1', 'P1': 'pt.1', 'B1': None, 'T1': None, 'G1': None, 'SC0': None}
DESSUS = {'F2': 'F1', 'E1': 'E0', 'SP2': 'SP1', 'D2': 'D1', 'I2': 'I1'}  # deuxième division : première division du même pays
TIRS = ['HS','AS','HST','AST','HxG','AxG']
COTES = ['AvgH','AvgD','AvgA','MaxH','MaxD','MaxA','AvgCH','AvgCD','AvgCA']

def charger(ligue):
    """Matchs joués + cotes (football-data.co.uk). ligue : un code de LIGUES."""
    L = []
    for f in sorted(glob.glob(f'{ICI}/fdco/[0-9]*_{ligue}.csv')):
        x = pd.read_csv(f, encoding='utf-8-sig', encoding_errors='replace').dropna(subset=['HomeTeam','FTHG']).copy().assign(saison=os.path.basename(f)[:4])
        L.append(x.reindex(columns=['saison','Date','HomeTeam','AwayTeam','FTHG','FTAG',*TIRS,*COTES]))
    d = pd.concat(L).rename(columns={'Date':'date','HomeTeam':'dom','AwayTeam':'ext','FTHG':'hg','FTAG':'ag'})
    d['date'] = pd.to_datetime(d.date, format='mixed', dayfirst=True)
    tapis = pd.MultiIndex.from_tuples([('2425','Union Berlin','Bochum'), ('2425','Montpellier','St Etienne')])
    d = d[~pd.MultiIndex.from_frame(d[['saison','dom','ext']]).isin(tapis)]  # score décidé hors terrain
    d = d[d.HST.notna() | d.AvgH.notna()]  # ni tirs ni cotes : forfait, match non joué
    d[COTES] = d[COTES].where(d[COTES] > 1)  # cotes erronées
    return d.sort_values('date', kind='stable').reset_index(drop=True)

def _coefs_tirs():
    """Valeur en buts d'un tir cadré / non cadré, estimée sur 2022-23 seulement (jamais testée)."""
    X, y = [], []
    for l in GRANDS:
        t = charger(l); t = t[t.saison == '2223'].dropna(subset=['HS','AS','HST','AST'])
        X += [np.c_[t.HST, t.HS-t.HST], np.c_[t.AST, t.AS-t.AST]]; y += [t.hg, t.ag]
    return np.linalg.lstsq(np.vstack(X).astype(float), np.concatenate(y), rcond=None)[0]

def ajouter_xg(d, ligue, reel=True):
    """Colonnes xh/xa : xG réel s'il existe, sinon estimé par les tirs.
    src : 0 = tirs, 1 = football-data (2026-27), 2 = FBref (jusqu'à 2024-25 + début 2025-26)"""
    a, b = _coefs_tirs(); d = d.copy()
    d['xh'], d['xa'] = a*d.HST + b*(d.HS-d.HST), a*d.AST + b*(d.AS-d.AST)
    d['src'] = 0
    if reel:
        k = d.HxG.notna() & d.AxG.notna()
        d.loc[k, 'xh'], d.loc[k, 'xa'], d.loc[k, 'src'] = d.HxG[k], d.AxG[k], 1
        h = pd.read_csv(f'{ICI}/xg_historique.csv', dtype={'saison': str}); h = h[h.ligue == ligue]
        z = d[['saison','dom','ext']].merge(h, on=['saison','dom','ext'], how='left', validate='many_to_one')
        k = (z.Home_xG.notna().to_numpy()) & (d.src == 0).to_numpy()
        d.loc[k, 'xh'], d.loc[k, 'xa'], d.loc[k, 'src'] = z.Home_xG.to_numpy()[k], z.Away_xG.to_numpy()[k], 2
    return d

class DixonColes:
    def __init__(self, demi_vie=180, ridge=2.0, promu=0.3, alpha=0.4, alpha_tirs=0.6):
        # alpha : poids des buts quand l'xG est réel ; alpha_tirs : quand il est estimé par les tirs
        self.alpha_tirs = alpha if alpha_tirs is None else alpha_tirs
        self.demi_vie, self.ridge, self.promu, self.alpha = demi_vie, ridge, promu, alpha

    def fit(self, d, date, equipes, promus=()):
        """Apprend uniquement sur les matchs joués strictement avant `date`."""
        d = d[(d.date < date) & d.hg.notna()]
        self.eq = sorted(set(d.dom) | set(d.ext) | set(equipes)); n = len(self.eq)
        ix = self.ix = {e: i for i, e in enumerate(self.eq)}
        h, a = d.dom.map(ix).to_numpy(), d.ext.map(ix).to_numpy()
        x, y = d.hg.to_numpy(float), d.ag.to_numpy(float)
        bx, by = x, y  # buts réels, gardés pour la correction des petits scores
        if min(self.alpha, self.alpha_tirs) < 1:
            u, v = d.xh.to_numpy(float), d.xa.to_numpy(float)
            for s in np.unique(d.src):  # chaque source de xG est ramenée au niveau des buts
                k = (d.src == s).to_numpy() & ~np.isnan(u)
                f_ = (x[k]+y[k]).sum() / (u[k]+v[k]).sum() if k.sum() >= 50 else 1.0
                u, v = np.where(k, u*f_, u), np.where(k, v*f_, v)
            al = np.where(d.src == 0, self.alpha_tirs, self.alpha)
            x = np.where(np.isnan(u), x, al*x + (1-al)*u)
            y = np.where(np.isnan(v), y, al*y + (1-al)*v)
        w = 0.5 ** ((date - d.date).dt.days.to_numpy() / self.demi_vie)
        # promus : ensemble (équipes supposées plus faibles) ou dictionnaire {équipe: niveau de départ, en multiple de self.promu}
        P = promus if isinstance(promus, dict) else dict.fromkeys(promus, -1.); pa = np.array([self.promu*P.get(e, 0.) for e in self.eq]); pd_ = -pa
        def f(p):
            mu, dom, A, D = p[0], p[1], p[2:2+n], p[2+n:]
            l1, l2 = np.exp(mu + dom + A[h] + D[a]), np.exp(mu + A[a] + D[h])
            r1, r2 = w * (l1 - x), w * (l2 - y)
            v = (w * (l1 - x*np.log(l1) + l2 - y*np.log(l2))).sum() \
                + self.ridge * (((A-pa)**2).sum() + ((D-pd_)**2).sum())
            gA = np.bincount(h, r1, n) + np.bincount(a, r2, n) + 2*self.ridge*(A-pa)
            gD = np.bincount(a, r1, n) + np.bincount(h, r2, n) + 2*self.ridge*(D-pd_)
            return v, np.r_[r1.sum()+r2.sum(), r1.sum(), gA, gD]
        p = minimize(f, np.r_[0.2, 0.2, pa, pd_], jac=True, method='L-BFGS-B').x
        self.mu, self.dom, self.A, self.D = p[0], p[1], p[2:2+n], p[2+n:]
        l1, l2 = np.exp(self.mu+self.dom+self.A[h]+self.D[a]), np.exp(self.mu+self.A[a]+self.D[h])
        def g(r):
            x, y = bx, by; t = np.ones(len(x))
            for c, z in (((x==0)&(y==0), 1-l1*l2*r), ((x==0)&(y==1), 1+l1*r), ((x==1)&(y==0), 1+l2*r), ((x==1)&(y==1), 1-r+0*l1)):
                t = np.where(c, z, t)
            return -(w*np.log(np.maximum(t, 1e-9))).sum()
        self.rho = minimize_scalar(g, bounds=(-.2, .2), method='bounded').x
        return self

    def scores(self, dom, ext, N=11):
        i, j, r = self.ix[dom], self.ix[ext], self.rho
        l1, l2 = np.exp(self.mu+self.dom+self.A[i]+self.D[j]), np.exp(self.mu+self.A[j]+self.D[i])
        M = np.outer(poisson.pmf(range(N), l1), poisson.pmf(range(N), l2))
        M[0,0] *= 1-l1*l2*r; M[0,1] *= 1+l1*r; M[1,0] *= 1+l2*r; M[1,1] *= 1-r
        return M / M.sum(), l1, l2

    def predire(self, dom, ext):
        M, l1, l2 = self.scores(dom, ext)
        tot = np.add.outer(range(len(M)), range(len(M)))
        s = np.unravel_index(M.argmax(), M.shape)
        return {'1': np.tril(M,-1).sum(), 'N': np.trace(M), '2': np.triu(M,1).sum(),
                '+2.5': M[tot>2].sum(), 'BTTS': M[1:,1:].sum(), 'xb_dom': l1, 'xb_ext': l2, 'score': f'{s[0]}-{s[1]}'}

RELEGUE = 0.  # niveau de départ d'une équipe descendue de première division, en multiple de `promu` (réglé sur 2023-24)
def contexte(d, saison, ligue=None):
    """Équipes de la saison et nouvelles venues : promues (plus faibles) ou reléguées de la division du dessus (niveau moyen)."""
    S = sorted(d.saison.unique()); k = S.index(saison)
    eq = lambda s: set(d[d.saison == s].dom)
    N = eq(saison) - eq(S[k-1]) if k else set()
    haut = set() if ligue not in DESSUS or not k else set(pd.read_csv(f'{ICI}/fdco/{S[k-1]}_{DESSUS[ligue]}.csv', encoding='utf-8-sig', encoding_errors='replace').HomeTeam.dropna())
    return eq(saison), {e: RELEGUE if e in haut else -1. for e in N}
