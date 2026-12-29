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
def ev(h, a, t, eu, fr): return dict(home_team=h, away_team=a, commence_time=t, bookmakers=[dict(key=k, title=n, markets=[dict(key='h2h', outcomes=[dict(name=h, price=o[0]), dict(name=a, price=o[2]), dict(name='Draw', price=o[1])])]) for k, n, o in [(f'b{i}', f'B{i}', eu) for i in range(6)]+fr])
FAUX = [ev('Everton','Manchester City','2026-12-29T20:15:00Z',(4.6,3.9,1.75),[('winamax_fr','Winamax (FR)',(4.4,3.8,1.82)),('betclic_fr','Betclic (FR)',(4.7,3.7,1.70))]),
        ev('Hull City','Leeds United','2026-12-29T19:30:00Z',(2.6,3.3,2.7),[('pmu_fr','PMU (FR)',(2.45,3.1,2.5))])]
if __name__ == '__main__':
    c.demander = lambda l: FAUX if l == 'E0' else []
    r = c.lire('E0', {'Everton':'Everton FC','Man City':'Manchester City FC','Hull':'Hull City AFC','Leeds':'Leeds United FC'}, pd.Timestamp('2026-12-29 21:00', tz='Europe/Paris'))
    assert set(r) == {('Everton','Man City')}, 'match commencé ignoré'
    assert r['Everton','Man City']['fr'] == [(4.7,'Betclic'),(3.8,'Winamax'),(1.82,'Winamax')]; print('lecture des cotes : ok')
