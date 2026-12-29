"""Génère site/index.html : matchs à venir (21 jours), paris retenus, derniers résultats."""
import json
import numpy as np, pandas as pd
from scipy.optimize import brentq
from modele import *
from pronos import calendrier
import suivi, cotes_api
NOM = {'Ein Frankfurt':'Eintracht Francfort',"M'gladbach":'Mönchengladbach','Ath Madrid':'Atlético Madrid','Ath Bilbao':'Athletic Bilbao','Sociedad':'Real Sociedad','Vallecano':'Rayo Vallecano','Espanol':'Espanyol','La Coruna':'La Corogne',"Nott'm Forest":'Nottingham Forest','Man City':'Manchester City','Man United':'Manchester United','FC Koln':'Cologne','Bayern Munich':'Bayern Munich','Alaves':'Alavés','Malaga':'Málaga','Santander':'Racing Santander','Celta':'Celta Vigo','Betis':'Betis Séville','Sevilla':'Séville FC','Barcelona':'Barcelone','Valencia':'Valence','Hamburg':'Hambourg','Mainz':'Mayence','Freiburg':'Fribourg','Augsburg':'Augsbourg','Roma':'AS Rome','Venezia':'Venise','Bologna':'Bologne','Genoa':'Genoa'}
UK = lambda j, h: pd.Timestamp(f'{j:%Y-%m-%d} {h}', tz='Europe/London').tz_convert('Europe/Paris')

def juste(o):
    """Probabilités du marché : cotes moyennes, marge retirée (méthode puissance)."""
    q = 1/np.asarray(o, float); return q**brentq(lambda k: (q**k).sum()-1, .5, 5)

COTE_MAX = 2.5  # au-delà, la règle n'a rien rapporté (voir etude.py et robustesse.py)
def paris(moy, mx):
    """Issues cotées sous 2,5 dont la meilleure cote dépasse la cote juste du marché."""
    p = juste(moy); return [{'i': int(i), 'c': float(mx[i]), 'j': round(1/p[i], 2), 'p': round(float(p[i]), 3)} for i in range(3) if p[i]*mx[i] > 1 and mx[i] < COTE_MAX]

def ligne(m, l, dom, ext):
    p = m.predire(dom, ext); M, *_ = m.scores(dom, ext)
    return {'l': l, 'h': NOM.get(dom, dom), 'a': NOM.get(ext, ext), 'p': [round(float(p[k]), 3) for k in '1N2'],
            'o': round(float(p['+2.5']), 3), 'b': round(float(p['BTTS']), 3), 's': p['score'], 'sp': round(float(M.max()), 3)}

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

def main():
    now = pd.Timestamp.now(tz='Europe/Paris'); auj = now.tz_localize(None).normalize()
    F = pd.read_csv(f'{ICI}/fdco/fixtures.csv', encoding='utf-8-sig', encoding_errors='replace')
    F['Date'] = pd.to_datetime(F.Date, dayfirst=True); cotes = {(r['Div'], r['HomeTeam'], r['AwayTeam']): r for _, r in F.iterrows()}
    futurs, passes, frais, nouveaux, res = [], [], {}, [], {}
    for l in LIGUES:
        d = ajouter_xg(charger(l), l); eq, pr = contexte(d, '2627'); frais[l] = f'{d.date.max():%Y-%m-%d}'
        res.update({(l, x.dom, x.ext): (x.date, x.hg, x.ag) for x in d[d.saison == '2627'].itertuples()})
        m = DixonColes().fit(d, auj, eq, pr); c, _ = calendrier(l, d)
        cle = bool(os.environ.get('ODDS_API_KEY')); api = {}
        if cle and ((c.date >= auj) & (c.date <= auj + pd.Timedelta(days=2))).any(): api = cotes_api.lire(l, {v: k for k, v in _.items()}, now)
        for x in c.itertuples():
            f = cotes.get((l, x.dom, x.ext)); f = f if f is not None and f['Date'] >= auj else None
            z = api.get((x.dom, x.ext))
            date, h = (z['envoi'].tz_localize(None).normalize(), None) if z else (f['Date'], f['Time']) if f is not None else (x.date, x.heure if l == 'E0' else None)
            if not auj <= date < auj + pd.Timedelta(days=21): continue
            r = ligne(m, l, x.dom, x.ext); r['i'] = fiche(d, x.dom, x.ext, date)
            if z: r['d'], r['t'] = f"{z['envoi']:%Y-%m-%d}", f"{z['envoi']:%H:%M}"
            elif isinstance(h, str): t = UK(date, h); r['d'], r['t'] = f'{t:%Y-%m-%d}', f'{t:%H:%M}'
            else: r['d'], r['t'] = f'{date:%Y-%m-%d}', x.heure if isinstance(x.heure, str) else None
            if z:  # cotes jouables en France, comparées au prix juste européen
                r['m'] = [round(v, 2) for v in z['moy']]; r['p'] = [round(float(v), 3) for v in juste(z['moy'])]; r['fr'] = z['fr']
                r['v'] = [{**v, 'b': z['fr'][v['i']][1]} for v in paris(z['moy'], [c_ for c_, b_ in z['fr']])] if z['fr'] else []
                nouveaux += [dict(ligue=l, date=r['d'], dom=x.dom, ext=x.ext, issue=v['i'], cote=v['c'], book=v['b'], juste=v['j'], proba=v['p'], envoi=z['envoi']) for v in r['v']]
            elif f is not None and f[COTES[:6]].notna().all():
                r['m'] = [float(f[k]) for k in COTES[:3]]; r['x'] = [float(f[k]) for k in COTES[3:6]]; r['v'] = paris(r['m'], r['x']); r['p'] = [round(float(v), 3) for v in juste(r['m'])]
                nouveaux += [dict(ligue=l, date=f'{date:%Y-%m-%d}', dom=x.dom, ext=x.ext, issue=v['i'], cote=v['c'], book='marché', juste=v['j'], proba=v['p'], envoi=UK(date, h)) for v in r['v'] if isinstance(h, str) and not cle]
            futurs.append(r)
        # derniers résultats, prédits comme avant le match (données antérieures au lundi de la semaine)
        rec = d[d.date > d.date.max() - pd.Timedelta(days=4)]
        for sem, g in rec.groupby(rec.date.dt.to_period('W')):
            mm = DixonColes().fit(d, sem.start_time, eq, pr)
            for x in g.itertuples():
                r = ligne(mm, l, x.dom, x.ext); r['d'] = f'{x.date:%Y-%m-%d}'; r['r'] = [int(x.hg), int(x.ag)]; o = [getattr(x, k) for k in COTES[:6]]
                r['v'] = paris(o[:3], o[3:]) if not pd.isna(o).any() else []; passes.append(r)
    futurs.sort(key=lambda r: (r['d'], list(LIGUES).index(r['l']), r['t'] or '99')); passes.sort(key=lambda r: r['d'], reverse=True)
    s = suivi.regler(suivi.inscrire(suivi.lire(), nouveaux, now), res); s.to_csv(suivi.FICHIER, index=False)
    S = [{'l': x.ligue, 'd': x.date, 'h': NOM.get(x.dom, x.dom), 'a': NOM.get(x.ext, x.ext), 'i': int(x.issue), 'c': float(x.cote), 'b': x.book, 'j': float(x.juste), 's': x.statut, 'g': float(x.gain)} for x in s.sort_values('date', ascending=False, kind='stable').itertuples()]
    D = {'maj': now.isoformat(timespec='minutes'), 'frais': frais, 'futurs': futurs, 'passes': passes, 'suivi': S}
    h = open(f'{ICI}/gabarit.html', encoding='utf-8').read().replace('/*DONNEES*/null', json.dumps(D, ensure_ascii=False, separators=(',', ':')).replace('<', '\\u003c'))
    os.makedirs(f'{ICI}/site', exist_ok=True)
    open(f'{ICI}/site/index.html', 'w', encoding='utf-8').write(h)
    print(len(futurs), 'à venir,', sum('m' in r for r in futurs), 'avec cotes,', len(passes), 'résultats,', len(S), 'paris fictifs,', len(h)//1024, 'Ko', frais)
if __name__ == '__main__': main()
