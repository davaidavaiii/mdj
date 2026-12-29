"""Génère site/index.html : matchs à venir (21 jours), choix par match, suivi, derniers résultats."""
import json
import numpy as np, pandas as pd
from scipy.optimize import brentq
from modele import *
from pronos import calendrier
import suivi, cotes_api
from equipes import AFFICHAGE, COMPLET, MAILLOTS
from choix import MARCHES, caler, choisir, gagne, probas
NOM = {**AFFICHAGE, 'Ein Frankfurt':'Eintracht Francfort',"M'gladbach":'Mönchengladbach','Ath Madrid':'Atlético Madrid','Ath Bilbao':'Athletic Bilbao','Sociedad':'Real Sociedad','Vallecano':'Rayo Vallecano','Espanol':'Espanyol','La Coruna':'La Corogne',"Nott'm Forest":'Nottingham Forest','Man City':'Manchester City','Man United':'Manchester United','FC Koln':'Cologne','Bayern Munich':'Bayern Munich','Alaves':'Alavés','Malaga':'Málaga','Santander':'Racing Santander','Celta':'Celta Vigo','Betis':'Betis Séville','Sevilla':'Séville FC','Barcelona':'Barcelone','Valencia':'Valence','Hamburg':'Hambourg','Mainz':'Mayence','Freiburg':'Fribourg','Augsburg':'Augsbourg','Roma':'AS Rome','Venezia':'Venise','Bologna':'Bologne','Genoa':'Genoa'}
UK = lambda j, h: pd.Timestamp(f'{j:%Y-%m-%d} {h}', tz='Europe/London').tz_convert('Europe/Paris')

def juste(o):
    """Probabilités du marché : cotes moyennes, marge retirée (méthode puissance)."""
    q = 1/np.asarray(o, float); return q**brentq(lambda k: (q**k).sum()-1, .5, 5)

def ligne(m, l, dom, ext, moy=None, buts=None, fr=None, fr_buts=None, fixes=None):
    """Probabilités et choix. fixes : choix déjà inscrits au suivi, qui ne changent plus."""
    _, a, b = m.scores(dom, ext); q = juste(moy) if moy is not None else None
    M = caler(a, b, m.rho, q, juste(buts)[0] if buts is not None else None); p = probas(M, q); s = np.unravel_index(M.argmax(), M.shape)
    h_, a_ = NOM.get(dom, dom), NOM.get(ext, ext); C = []
    for t, k in zip('RB', fixes or choisir(p)):
        c = {'t': t, 'k': k, 'n': MARCHES[k][1].format(h=h_, a=a_), 'p': round(p[k], 3)}
        f = fr['1N2'.index(k)] if fr and k in ('1', 'N', '2') else fr_buts[k == 'U25'] if fr_buts and k in ('O25', 'U25') else None
        if f: c['c'], c['b'] = f
        C.append(c)
    return {'l': l, 'h': h_, 'a': a_, 'p': [round(p[k], 3) for k in '1N2'], 's': f'{s[0]}-{s[1]}', 'sp': round(float(M.max()), 3), 'c': C,
            'g': [int(round(v)) for v in (M[:7, :7]/M[:7, :7].sum()*1e4).ravel()],  # chances de chaque score, de 0-0 à 6-6 (paris liés d'un même match)
            'q': {k: round(p[k], 3) for k in ('1N', 'N2', 'O15', 'O25', 'O35', 'U25', 'U35', 'BO')}}

def fiche(d, dom, ext, date):
    """Forme, moyennes et confrontations, d'après les matchs joués avant `date`. Informatif : n'entre pas dans le calcul."""
    d = d[d.date < date]
    def eq(e):
        x = d[(d.dom == e) | (d.ext == e)].tail(10); L = []
        for r in x.itertuples():
            c = r.dom == e; L.append((r.hg, r.ag, r.xh, r.xa) if c else (r.ag, r.hg, r.xa, r.xh)); L[-1] += (NOM.get(r.ext, r.ext) if c else NOM.get(r.dom, r.dom), 'dom.' if c else 'ext.')
        if not L: return None
        m = lambda i: round(float(np.nanmean([v[i] for v in L])), 2)
        return {'f': [['V' if a > b else 'N' if a == b else 'D', f'{int(a)}-{int(b)}', adv, ou] for a, b, _, _, adv, ou in L[-5:]][::-1],
                'bp': m(0), 'bc': m(1), 'xp': m(2), 'xc': m(3), 'n': len(L), 'j': int((date - x.date.max()).days)}
    k = d[((d.dom == dom) & (d.ext == ext)) | ((d.dom == ext) & (d.ext == dom))].tail(6)
    return {'h': eq(dom), 'a': eq(ext), 'c': [[f'{r.date:%Y-%m-%d}', NOM.get(r.dom, r.dom), NOM.get(r.ext, r.ext), int(r.hg), int(r.ag)] for r in k.itertuples()][::-1]}

def a_venir(l, d, eq, F, auj, now):
    """Matchs à venir {(dom, ext): (date, coup d'envoi ou None)} et noms complets des équipes.
    Calendrier openfootball s'il existe, corrigé par football-data puis par the-odds-api.com, plus à jour."""
    M = {}
    if LIGUES[l]:
        c, nom = calendrier(l, d); noms = {v: k for k, v in nom.items()}
        for x in c.itertuples():
            if x.date >= auj: M[x.dom, x.ext] = (x.date, UK(x.date, x.heure) if l in ('E0', 'E1') and isinstance(x.heure, str) else None)
    else: noms = {e: COMPLET.get(e, e) for e in eq}
    for r in F[(F.Div == l) & (F.Date >= auj)].itertuples():
        if r.HomeTeam in eq and r.AwayTeam in eq: M[r.HomeTeam, r.AwayTeam] = (r.Date, UK(r.Date, r.Time) if isinstance(r.Time, str) else None)
    for h, a, t in cotes_api.calendrier(l, noms, now): M[h, a] = (t.tz_localize(None).normalize(), t)
    joues = {}
    for x in d[d.date >= auj - pd.Timedelta(days=3)].itertuples(): joues[x.dom, x.ext] = x.date
    return {k: v for k, v in M.items() if v[0] >= auj and k not in joues}, noms

def main():
    now = pd.Timestamp.now(tz='Europe/Paris'); auj = now.tz_localize(None).normalize()
    F = pd.read_csv(f'{ICI}/fdco/fixtures.csv', encoding='utf-8-sig', encoding_errors='replace')
    F['Date'] = pd.to_datetime(F.Date, dayfirst=True); cotes = {(r['Div'], r['HomeTeam'], r['AwayTeam']): r for _, r in F.iterrows()}
    futurs, passes, frais, nouveaux, res, s = [], [], {}, [], {}, suivi.lire()
    pris = {(l, d, h, a): list(g.sort_values('type', ascending=False).choix) for (l, d, h, a), g in s.groupby(['ligue','date','dom','ext'])}
    for l in LIGUES:
        d = ajouter_xg(charger(l), l); eq, pr = contexte(d, '2627', l); frais[l] = f'{d.date.max():%Y-%m-%d}'
        for x in d[d.saison == '2627'].itertuples(): res.setdefault((l, x.dom, x.ext), []).append((x.date, x.hg, x.ag))
        m = DixonColes().fit(d, auj, eq, pr); cal, noms = a_venir(l, d, eq, F, auj, now)
        cle = bool(os.environ.get('ODDS_API_KEY')); api = {}
        fin = auj + pd.Timedelta(days=int(l in GRANDS))  # grands championnats : relevé aussi la veille ; les autres le jour même, pour tenir dans les 500 crédits
        if cle and any(v[0] <= fin for v in cal.values()): api = cotes_api.lire(l, noms, now)
        for (dom, ext), (date, t) in cal.items():
            f = cotes.get((l, dom, ext)); f = f if f is not None and f['Date'] >= auj else None
            z = api.get((dom, ext)); k = {}
            if z: t = z['envoi']; date = t.tz_localize(None).normalize(); k = dict(moy=z['moy'], buts=z['buts'], fr=z['fr'], fr_buts=z['fr_buts'])
            elif f is not None and f[COTES[:3]].notna().all():
                k = dict(moy=[float(f[v]) for v in COTES[:3]], buts=[float(f['Avg>2.5']), float(f['Avg<2.5'])] if f[['Avg>2.5','Avg<2.5']].notna().all() else None)
            if not auj <= date < auj + pd.Timedelta(days=21): continue
            j = f'{t if t is not None else date:%Y-%m-%d}'
            r = ligne(m, l, dom, ext, **k, fixes=pris.get((l, j, dom, ext))); r['i'] = fiche(d, dom, ext, date)
            r['d'], r['t'], r['m'] = j, f'{t:%H:%M}' if t is not None else None, bool(k)
            if j == f'{auj:%Y-%m-%d}':
                envoi = t if t is not None else pd.Timestamp(f'{j} 12:00', tz='Europe/Paris')
                nouveaux += [dict(ligue=l, date=j, dom=dom, ext=ext, type=c_['t'], choix=c_['k'], proba=c_['p'], cote=c_.get('c'), book=c_.get('b'), envoi=envoi) for c_ in r['c']]
            futurs.append(r)
        # derniers résultats, prédits comme avant le match (données antérieures au lundi de la semaine)
        rec = d[d.date > d.date.max() - pd.Timedelta(days=4)]
        for sem, g in rec.groupby(rec.date.dt.to_period('W')):
            mm = DixonColes().fit(d, sem.start_time, eq, pr)
            for x in g.itertuples():
                o = [getattr(x, k) for k in COTES[:3]]; r = ligne(mm, l, x.dom, x.ext, moy=None if pd.isna(o).any() else o)
                r['d'] = f'{x.date:%Y-%m-%d}'; r['r'] = [int(x.hg), int(x.ag)]; del r['g']; r['c'] = [{**c_, 'g': gagne(c_['k'], x.hg, x.ag)} for c_ in r['c']]; passes.append(r)
    futurs.sort(key=lambda r: (r['d'], list(LIGUES).index(r['l']), r['t'] or '99')); passes.sort(key=lambda r: r['d'], reverse=True)
    s = suivi.regler(suivi.inscrire(s, nouveaux, now), res); s.to_csv(suivi.FICHIER, index=False)
    S = [{'l': x.ligue, 'd': x.date, 'h': NOM.get(x.dom, x.dom), 'a': NOM.get(x.ext, x.ext), 't': x.type, 'n': MARCHES[x.choix][1].format(h=NOM.get(x.dom, x.dom), a=NOM.get(x.ext, x.ext)),
          'p': float(x.proba), 'c': None if pd.isna(x.cote) else float(x.cote), 's': x.statut} for x in s.sort_values('date', ascending=False, kind='stable').itertuples()]
    scores = [[f'{v[0]:%Y-%m-%d}', NOM.get(k[1], k[1]), NOM.get(k[2], k[2]), int(v[1]), int(v[2]), k[0]] for k, V in res.items() for v in V]  # règle les paris de l'onglet Bankroll
    D = {'maj': now.isoformat(timespec='minutes'), 'frais': frais, 'futurs': futurs, 'passes': passes, 'suivi': S, 'scores': scores, 'maillots': MAILLOTS}
    h = open(f'{ICI}/gabarit.html', encoding='utf-8').read().replace('/*DONNEES*/null', json.dumps(D, ensure_ascii=False, separators=(',', ':')).replace('<', '\\u003c'))
    os.makedirs(f'{ICI}/site', exist_ok=True)
    open(f'{ICI}/site/index.html', 'w', encoding='utf-8').write(h)
    print(len(futurs), 'à venir,', sum(r['m'] for r in futurs), 'avec cotes,', len(passes), 'résultats,', len(S), 'choix suivis,', len(h)//1024, 'Ko', frais)
if __name__ == '__main__': main()
