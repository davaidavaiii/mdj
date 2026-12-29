"""Taux de réussite des choix, sur 2024-25 à 2026-27, sans jamais utiliser l'avenir."""
import glob
from multiprocessing import Pool
import numpy as np, pandas as pd
from scipy.optimize import brentq
from modele import *
from choix import *
def juste(o): q = 1/np.asarray(o, float); return q**brentq(lambda k: (q**k).sum()-1, .3, 6)
SAISONS = ('2425','2526','2627')
def tache(l):
    d = ajouter_xg(charger(l), l); T = []
    for f in sorted(glob.glob(f'{ICI}/fdco/[0-9]*_{l}.csv')):
        x = pd.read_csv(f, encoding='utf-8-sig', encoding_errors='replace').dropna(subset=['HomeTeam','FTHG'])
        T.append(x[['Date','HomeTeam','AwayTeam','Avg>2.5','Avg<2.5']].set_axis(['date','dom','ext','ao','au'], axis=1).assign(date=lambda v: pd.to_datetime(v.date, format='mixed', dayfirst=True)))
    d = d.merge(pd.concat(T), on=['date','dom','ext'], how='left'); d[['ao','au']] = d[['ao','au']].where(d[['ao','au']] > 1); R = []
    for s in SAISONS:
        eq, pr = contexte(d, s, l)
        for w, g in d[d.saison==s].groupby(d.date.dt.to_period('W')):
            m = DixonColes().fit(d, w.start_time, eq, pr)
            for r in g.dropna(subset=['AvgH','ao','au']).itertuples():
                _, a, b = m.scores(r.dom, r.ext); q = juste([r.AvgH, r.AvgD, r.AvgA]); o = juste([r.ao, r.au])[0]
                for src, M, qq in (('modèle', caler(a, b, m.rho), None), ('cotes 1N2', caler(a, b, m.rho, q), q), ('cotes 1N2+buts', caler(a, b, m.rho, q, o), q)):
                    p = probas(M, qq); c = choisir(p); z = {k: gagne(k, r.hg, r.ag) for k in MARCHES}
                    cote = {'1': r.AvgH, '2': r.AvgA, 'O25': r.ao, 'U25': r.au}
                    R.append((l, r.date, f'{r.dom}-{r.ext}', src, *c, p[c[0]], p[c[1]], ensemble(M, p, c), z[c[0]], z[c[1]], cote.get(c[0]), cote.get(c[1]), *[-np.log(p[k] if z[k] else 1-p[k]) for k in ('O15','O25','O35','BO')]))
    return R
def bilan(t):
    print(t.groupby('src')[['O15','O25','O35','BO']].mean().round(4)); t = t[t.src=='cotes 1N2+buts']; print(len(t), 'matchs')
    for n, k, p, z, c in (('RÉSULTAT','r','pr','zr','cr'), ('BUTS','b','pb','zb','cb')):
        g = t.groupby(k).agg(n=(z,'size'), annonce=(p,'mean'), reussi=(z,'mean')); g['rendement cote moyenne'] = [((x[z]*x[c]-1).mean() if x[c].notna().all() else np.nan) for _, x in t.groupby(k)]
        print(n, 'réussite globale %.1f%%' % (100*t[z].mean())); print(g.round(3))
    a = pd.DataFrame({'p': np.r_[t.pr, t.pb], 'z': np.r_[t.zr, t.zb].astype(float)}); print(a.groupby(pd.cut(a.p, [0,.6,.65,.7,.75,.8,1])).agg(annonce=('p','mean'), reussi=('z','mean'), n=('z','size')).round(3))
    t['zj'] = t.zr & t.zb; print('MÊME MATCH (résultat + buts) : annoncé %.1f%%, réussi %.1f%%, simple multiplication %.1f%%' % (100*t.pj.mean(), 100*t.zj.mean(), 100*(t.pr*t.pb).mean()))
    print(t.groupby(pd.cut(t.pj, [0,.4,.45,.5,.55,.6,1])).agg(annonce=('pj','mean'), multiplie=('pr', lambda x: (x*t.loc[x.index,'pb']).mean()), reussi=('zj','mean'), n=('zj','size')).round(3))
    # combinés : le choix le plus sûr de chaque match, puis les n meilleurs du jour
    t = t.reset_index(drop=True); t['p'] = t[['pr','pb']].max(axis=1); t['z'] = np.where(t.pr >= t.pb, t.zr, t.zb).astype(bool)
    print('COMBINÉS (une sélection par match, les plus sûres du jour, 5 ligues réunies)')
    for n in (2, 3, 4, 5):
        g = [x.nlargest(n, 'p') for _, x in t.groupby('jour') if len(x) >= n]
        a, r = np.array([x.p.prod() for x in g]), np.array([x.z.all() for x in g]); print(f'  {n} sélections : {len(g)} jours, annoncé {a.mean():.1%}, réussi {r.mean():.1%} ± {1.96*r.std()/len(r)**.5:.1%}')
    print('AVEC MYMATCH (résultat + buts du même match)')
    for nom, mm, seuls in (('1 MyMatch + 1 pari', 1, 1), ('1 MyMatch + 2 paris', 1, 2), ('2 MyMatch', 2, 0), ('3 sélections, le plus sûr des deux types', 0, 3)):
        P, Z = [], []
        for _, x in t.groupby('jour'):
            if len(x) < max(mm+seuls, 2) or (seuls == 3 and len(x) < 3): continue
            def un(k):  # le MyMatch k et les paris simples les plus sûrs des autres matchs
                o = x.drop(k).nlargest(seuls if mm else 1, 'p'); return x.pj[k]*o.p.prod(), x.zj[k] and o.z.all()
            if mm == 2: o = x.nlargest(2, 'pj'); r = (o.pj.prod(), o.zj.all())
            else: r = max((un(k) for k in x.index), key=lambda v: v[0])
            if seuls == 3: o = x.nlargest(3, 'p'); r = max(r, (o.p.prod(), o.z.all()), key=lambda v: v[0])
            P.append(r[0]); Z.append(bool(r[1]))
        print(f'  {nom} : {len(P)} jours, annoncé {np.mean(P):.1%}, réussi {np.mean(Z):.1%} ± {1.96*np.std(Z)/len(Z)**.5:.1%}')
if __name__ == '__main__':
    with Pool(4) as P: T = pd.DataFrame(sum(P.map(tache, LIGUES, chunksize=1), []), columns='ligue jour match src r b pr pb pj zr zb cr cb O15 O25 O35 BO'.split())
    T.to_pickle(os.environ.get('SORTIE', f'{ICI}/choix.pkl'))
    for src in ('cotes 1N2+buts', 'modèle'):
        t = T[T.src == src]; g = t.groupby('ligue'); e = 100*(t.zr.astype(float).groupby(t.ligue).std()/g.size()**.5*1.96)
        print(f'PAR CHAMPIONNAT, {src}'); print(pd.DataFrame({'n': g.size(), 'résultat annoncé': 100*g.pr.mean(), 'réussi': 100*g.zr.mean(), '±': e, 'buts annoncé': 100*g.pb.mean(), 'réussi ': 100*g.zb.mean(), 'MyMatch annoncé': 100*g.pj.mean(), 'réussi  ': 100*g.zj.mean() if 'zj' in t else 100*(t.zr & t.zb).groupby(t.ligue).mean()}).reindex(LIGUES).round(1).to_string())
    for titre, T_ in (('5 GRANDS', T[T.ligue.isin(GRANDS)]), ('TOUS', T)): print('=====', titre); bilan(T_)
