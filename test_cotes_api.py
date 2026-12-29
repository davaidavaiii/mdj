"""Essais de cotes_api avec des réponses simulées (aucun appel réseau, aucun crédit)."""
import pandas as pd, cotes_api as c
from modele import charger, LIGUES
from pronos import calendrier
API = {'F1':['Paris Saint Germain','Marseille','Lyon','AS Monaco','Lille','Nice','RC Lens','Rennes','Strasbourg','Brest','Toulouse','Le Havre','Angers','Lorient','Auxerre','Paris FC','Troyes','Le Mans'],
 'E0':['Manchester United','Manchester City','Tottenham Hotspur','Brighton and Hove Albion','Nottingham Forest','Newcastle United','Leeds United','Ipswich Town','Hull City','Coventry City','Arsenal','Aston Villa','Bournemouth','Brentford','Chelsea','Crystal Palace','Everton','Fulham','Liverpool','Sunderland'],
 'SP1':['Atlético Madrid','Athletic Bilbao','Alavés','CA Osasuna','Real Sociedad','Rayo Vallecano','Espanyol','Celta Vigo','Real Betis','Deportivo La Coruña','Racing Santander','Málaga','Barcelona','Elche CF','Getafe','Levante','Real Madrid','Sevilla','Valencia','Villarreal'],
 'D1':['1. FC Köln','Bayer Leverkusen','Borussia Monchengladbach','Borussia Dortmund','FSV Mainz 05','Eintracht Frankfurt','Bayern Munich','Hamburger SV','Union Berlin','Werder Bremen','TSG Hoffenheim','VfB Stuttgart','SC Freiburg','RB Leipzig','Augsburg','FC Schalke 04','SC Paderborn','SV Elversberg'],
 'I1':['Inter Milan','AC Milan','AS Roma','Atalanta BC','Juventus','Napoli','Lazio','Fiorentina','Bologna','Torino','Udinese','Genoa','Cagliari','Parma','Como','Lecce','Sassuolo','Monza','Frosinone','Venezia']}
VRAI = {'Paris Saint Germain':'Paris SG','Paris FC':'Paris FC','AS Monaco':'Monaco','RC Lens':'Lens','Manchester United':'Man United','Manchester City':'Man City','Tottenham Hotspur':'Tottenham','Brighton and Hove Albion':'Brighton','Nottingham Forest':"Nott'm Forest",'Newcastle United':'Newcastle','Leeds United':'Leeds','Ipswich Town':'Ipswich','Hull City':'Hull','Coventry City':'Coventry','Atlético Madrid':'Ath Madrid','Athletic Bilbao':'Ath Bilbao','Alavés':'Alaves','CA Osasuna':'Osasuna','Real Sociedad':'Sociedad','Rayo Vallecano':'Vallecano','Espanyol':'Espanol','Celta Vigo':'Celta','Real Betis':'Betis','Deportivo La Coruña':'La Coruna','Racing Santander':'Santander','Málaga':'Malaga','Elche CF':'Elche','1. FC Köln':'FC Koln','Bayer Leverkusen':'Leverkusen','Borussia Monchengladbach':"M'gladbach",'Borussia Dortmund':'Dortmund','FSV Mainz 05':'Mainz','Eintracht Frankfurt':'Ein Frankfurt','Hamburger SV':'Hamburg','TSG Hoffenheim':'Hoffenheim','VfB Stuttgart':'Stuttgart','SC Freiburg':'Freiburg','FC Schalke 04':'Schalke 04','SC Paderborn':'Paderborn','SV Elversberg':'Elversberg','Inter Milan':'Inter','AC Milan':'Milan','AS Roma':'Roma','Atalanta BC':'Atalanta'}
for l in LIGUES:
    _, nom = calendrier(l, charger(l)); r = c.relier(set(API[l]), {v: k for k, v in nom.items()})
    faux = {n: r.get(n) for n in API[l] if r.get(n) != VRAI.get(n, n)}; print(l, len(r), 'équipes reliées', faux or 'ok'); assert not faux
def ev(h, a, t, eu, fr, buts=(1.9, 1.95)):
    tot = lambda o: dict(key='totals', outcomes=[dict(name='Over', price=o[0], point=2.5), dict(name='Under', price=o[1], point=2.5), dict(name='Over', price=9, point=4.5)])
    return dict(home_team=h, away_team=a, commence_time=t, bookmakers=[dict(key=k, title=n, markets=[dict(key='h2h', outcomes=[dict(name=h, price=o[0]), dict(name=a, price=o[2]), dict(name='Draw', price=o[1])]), tot(buts)]) for k, n, o in [(f'b{i}', f'B{i}', eu) for i in range(4)]+fr])
FAUX = [ev('Everton','Manchester City','2026-12-29T20:15:00Z',(4.6,3.9,1.75),[('winamax_fr','Winamax (FR)',(4.4,3.8,1.82)),('betclic_fr','Betclic (FR)',(4.7,3.7,1.70))], (1.6, 2.4)),
        ev('Hull City','Leeds United','2026-12-29T19:30:00Z',(2.6,3.3,2.7),[('pmu_fr','PMU (FR)',(2.45,3.1,2.5))])]
if __name__ == '__main__':
    r = {(m['dom'], m['ext']): m for m in c.extraire(FAUX, {'Everton':'Everton FC','Man City':'Manchester City FC','Hull':'Hull City AFC','Leeds':'Leeds United FC'})}
    e = r['Everton','Man City']; assert e['fr'] == [[4.7,'Betclic'],[3.8,'Winamax'],[1.82,'Winamax']] and e['fr_buts'][0][0] == 1.6 and [round(v, 2) for v in e['buts']] == [1.6, 2.4]; print('lecture des cotes : ok')
    # cache : un relevé récent n'est pas redemandé, une panne garde l'ancien
    import tempfile, os; c.CACHE = os.path.join(tempfile.mkdtemp(), 'c.json'); n = []; E = {'Everton':'Everton FC','Man City':'Manchester City FC','Hull':'Hull City AFC','Leeds':'Leeds United FC'}
    c.demander = lambda l: n.append(1) or FAUX; T = lambda h: pd.Timestamp('2026-12-29 06:00', tz='Europe/Paris') + pd.Timedelta(hours=h)
    assert len(c.lire('E0', E, T(0))) == 2 and len(c.lire('E0', E, T(10))) == 2 and len(n) == 1
    c.demander = lambda l: None; assert len(c.lire('E0', E, T(24))) == 2 and c.lire('E0', E, T(60)) == {}; print('cache des cotes : ok')
    # suivi
    import suivi; now = T(6); b = lambda dom, t, k, h=20: dict(ligue='E0', date='2026-12-29', dom=dom, ext='X', type=t, choix=k, proba=.7, cote=1.5, book='PMU', envoi=T(h-6))
    s = suivi.inscrire(pd.DataFrame(columns=suivi.COLS), [b('A','R','1'), b('A','B','O25'), b('B','R','N2'), b('Z','R','1', 11)], now); s = suivi.inscrire(s, [b('A','R','2')], now); assert list(s.choix) == ['1','O25','N2']
    s = suivi.regler(s, {('E0','A','X'): (pd.Timestamp('2026-12-29'), 1, 0), ('E0','B','X'): (pd.Timestamp('2027-01-20'), 1, 1)}); assert list(s.statut) == ['gagne','perdu','annule']; print('suivi : ok')
