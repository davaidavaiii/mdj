"""Tentative de démolition de la règle « prix juste + cote < 2,5 »."""
import glob, os, numpy as np, pandas as pd
from modele import ICI, GRANDS as LIGUES
from etude import juste
T = []
for l in LIGUES:
    for f in sorted(glob.glob(f'{ICI}/histo/*_{l}.csv')+glob.glob(f'{ICI}/fdco/[0-9]*_{l}.csv')):
        x = pd.read_csv(f, encoding='utf-8-sig', encoding_errors='replace').dropna(subset=['HomeTeam','FTHG'])
        if 'BbAvH' in x: x = x.rename(columns={f'Bb{a}{r}': f'{b}{r}' for a, b in (('Mx','Max'),('Av','Avg')) for r in 'HDA'})
        x['s'] = os.path.basename(f)[:4]; x['l'] = l; T.append(x)
D = pd.concat(T, ignore_index=True).copy(); tr = lambda b: [f'{b}{r}' for r in 'HDA']
D = D[(D[tr('Avg')+tr('Max')] > 1).all(axis=1)].reset_index(drop=True)
q = juste(D[tr('Avg')].to_numpy()); O = D[tr('Max')].to_numpy(float); y = np.where(D.FTHG>D.FTAG, 0, np.where(D.FTHG==D.FTAG, 1, 2)); W = np.arange(3)==y[:,None]
S = np.repeat(D.s.to_numpy()[:,None], 3, 1); av = D[tr('Avg')].to_numpy()
def ic(k, o=O): x = np.where(W, o-1, -1.)[k]; return f'n={len(x):6} {100*x.mean():+5.1f}% ± {196*x.std()/max(len(x),1)**.5:.1f}' if len(x) > 20 else f'n={len(x)} trop peu'
R = (q*O > 1)
print('seuil de cote   ', *[f'\n  < {c}: {ic(R&(O<c))}' for c in (1.5, 1.8, 2, 2.2, 2.5, 2.8, 3, 3.5)])
R &= O < 2.5
print('par issue', *[f'\n  {n}: {ic(R&(np.arange(3)==i))}' for i, n in enumerate(('domicile','nul','extérieur'))])
print('par ligue', *[f'\n  {l}: {ic(R&(D.l.to_numpy()==l)[:,None])}' for l in LIGUES])
print('sans cotes suspectes (max > moyenne +10%) :', ic(R&(O<1.1*av)))
print('cote obtenue un peu moins bonne', *[f'\n  -{100*e:.0f}%: {ic(R, O*(1-e))}' for e in (.01,.02,.03)])
print('témoin : même cotes < 2,5 mais SOUS le prix juste :', ic((q*O<=1)&(O<2.5)))
print('témoin : tout parier cote < 2,5 à la meilleure cote :', ic(O<2.5))
C = D[tr('AvgC')].to_numpy(float); ok = (C > 1).all(axis=1); cl = np.full_like(q, np.nan); cl[ok] = juste(C[ok]); k = R&ok[:,None]
z = (cl*O-1)[k]; print(f'\nvaleur attendue selon la cote de CLÔTURE (2019-27) : {100*z.mean():+.2f}% ± {196*z.std()/len(z)**.5:.2f} sur {len(z)} paris ; par saison', ' '.join(f'{t}:{100*(cl*O-1)[k&(S==t)].mean():+.1f}' for t in sorted(set(S[k]))))
print('\nun seul bookmaker, même règle')
for b, n in (('B365','Bet365'),('BW','Bwin'),('PS','Pinnacle'),('WH','William Hill'),('IW','Interwetten'),('VC','BetVictor'),('BV','BetVictor(27)'),('PP','Paddy Power'),('BFD','Betfred'),('SKB','Sky'),('BF','Betfair'),('BFE','Betfair Exchange'),('1XB','1xBet'),('CL','Coral'),('LB','Ladbrokes')):
    if f'{b}H' not in D: continue
    o = D[tr(b)].apply(pd.to_numeric, errors='coerce').to_numpy(float); n_ = (o > 1).all(axis=1).sum(); print(f'  {n:17} {n_:6} matchs cotés | {ic((q*o>1)&(o<2.5), o)}')
nb = lambda bs: np.nanmax(np.stack([D[tr(b)].apply(pd.to_numeric, errors='coerce').to_numpy(float) for b in bs if f'{b}H' in D]), 0)
o = nb(['B365','BW']); print('  meilleur de Bet365 + Bwin             |', ic((q*o>1)&(o<2.5), o))
o = nb(['B365','BW','IW','WH','VC','BV','PP','BFD','SKB','BF','LB']); print('  meilleur de ~5-8 grands bookmakers    |', ic((q*o>1)&(o<2.5), o), '| 2012-22', ic((q*o>1)&(o<2.5)&(S<'2223'), o), '| 2022-27', ic((q*o>1)&(o<2.5)&(S>='2223'), o))
