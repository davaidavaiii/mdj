"""Convertit les xG historiques (worldfootballR_data / FBref) en xg_historique.csv, avec les noms de football-data."""
import sys, numpy as np, pandas as pd, pyreadr
from scipy.optimize import linear_sum_assignment
sys.path.insert(0, sys.argv[1])
from modele import charger, ICI
out = []
for l, p in {'F1':'FRA','E0':'ENG','SP1':'ESP','D1':'GER','I1':'ITA'}.items():
    x = list(pyreadr.read_r(f'{ICI}/xg_hist/{p}.rds').values())[0]
    x = x[(x.Tier=='1st') & (x.Gender=='M') & x.Home_xG.notna() & x.Season_End_Year.between(2023, 2026)].copy()
    x['Date'] = pd.to_datetime(x.Date); d = charger(l)
    for an, g in x.groupby('Season_End_Year'):
        s = f'{int(an)-2001}{int(an)-2000}'; j = d[d.saison == s]
        A, B = sorted(set(g.Home)|set(g.Away)), sorted(set(j.dom)|set(j.ext))
        def cles(t, h, a, da, x1, x2): 
            K = {}
            for r in t[[h, a, da, x1, x2]].itertuples(index=False):
                K.setdefault(r[0], set()).add((r[2], 'D', r[3], r[4])); K.setdefault(r[1], set()).add((r[2], 'E', r[3], r[4]))
            return K
        KA, KB = cles(g,'Home','Away','Date','HomeGoals','AwayGoals'), cles(j,'dom','ext','date','hg','ag')
        S = np.array([[len(KA[a] & KB[b]) for b in B] for a in A]); i, k = linear_sum_assignment(-S)
        nom = {A[u]: B[v] for u, v in zip(i, k)}
        g = g.assign(saison=s, dom=g.Home.map(nom), ext=g.Away.map(nom))
        m = g.merge(j[['saison','dom','ext','hg','ag']], on=['saison','dom','ext'])
        # la jointure doit tomber sur les mêmes matchs : on ne garde que les scores identiques
        ok = (m.hg == m.HomeGoals) & (m.ag == m.AwayGoals)
        print(l, s, f'xG {len(g)} joints {len(m)} scores identiques {ok.sum()} | corr. min {S[i,k].min()} | xG moyen {m.Home_xG.mean():.2f}/{m.Away_xG.mean():.2f} buts {m.hg.mean():.2f}/{m.ag.mean():.2f}')
        out.append(m[ok].assign(ligue=l)[['ligue','saison','dom','ext','Home_xG','Away_xG']])
pd.concat(out).to_csv(f'{ICI}/xg_historique.csv', index=False)
