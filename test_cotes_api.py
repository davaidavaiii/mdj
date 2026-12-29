"""Essais de cotes_api avec des réponses simulées (aucun appel réseau, aucun crédit)."""
import pandas as pd, cotes_api as c
from modele import charger, contexte, GRANDS, LIGUES
from equipes import COMPLET
from pronos import calendrier
API = {'F1':['Paris Saint Germain','Marseille','Lyon','AS Monaco','Lille','Nice','RC Lens','Rennes','Strasbourg','Brest','Toulouse','Le Havre','Angers','Lorient','Auxerre','Paris FC','Troyes','Le Mans'],
 'E0':['Manchester United','Manchester City','Tottenham Hotspur','Brighton and Hove Albion','Nottingham Forest','Newcastle United','Leeds United','Ipswich Town','Hull City','Coventry City','Arsenal','Aston Villa','Bournemouth','Brentford','Chelsea','Crystal Palace','Everton','Fulham','Liverpool','Sunderland'],
 'SP1':['Atlético Madrid','Athletic Bilbao','Alavés','CA Osasuna','Real Sociedad','Rayo Vallecano','Espanyol','Celta Vigo','Real Betis','Deportivo La Coruña','Real Racing Club de Santander','Málaga','Barcelona','Elche CF','Getafe','Levante','Real Madrid','Sevilla','Valencia','Villarreal'],
 'D1':['1. FC Köln','Bayer Leverkusen','Borussia Monchengladbach','Borussia Dortmund','FSV Mainz 05','Eintracht Frankfurt','Bayern Munich','Hamburger SV','Union Berlin','Werder Bremen','TSG Hoffenheim','VfB Stuttgart','SC Freiburg','RB Leipzig','Augsburg','FC Schalke 04','SC Paderborn','Elversberg'],
 'I1':['Inter Milan','AC Milan','AS Roma','Atalanta BC','Juventus','Napoli','Lazio','Fiorentina','Bologna','Torino','Udinese','Genoa','Cagliari','Parma','Como','Lecce','Sassuolo','Monza','Frosinone','Venezia']}
VRAI = {'Paris Saint Germain':'Paris SG','Paris FC':'Paris FC','AS Monaco':'Monaco','RC Lens':'Lens','Manchester United':'Man United','Manchester City':'Man City','Tottenham Hotspur':'Tottenham','Brighton and Hove Albion':'Brighton','Nottingham Forest':"Nott'm Forest",'Newcastle United':'Newcastle','Leeds United':'Leeds','Ipswich Town':'Ipswich','Hull City':'Hull','Coventry City':'Coventry','Atlético Madrid':'Ath Madrid','Athletic Bilbao':'Ath Bilbao','Alavés':'Alaves','CA Osasuna':'Osasuna','Real Sociedad':'Sociedad','Rayo Vallecano':'Vallecano','Espanyol':'Espanol','Celta Vigo':'Celta','Real Betis':'Betis','Deportivo La Coruña':'La Coruna','Real Racing Club de Santander':'Santander','Málaga':'Malaga','Elche CF':'Elche','1. FC Köln':'FC Koln','Bayer Leverkusen':'Leverkusen','Borussia Monchengladbach':"M'gladbach",'Borussia Dortmund':'Dortmund','FSV Mainz 05':'Mainz','Eintracht Frankfurt':'Ein Frankfurt','Hamburger SV':'Hamburg','TSG Hoffenheim':'Hoffenheim','VfB Stuttgart':'Stuttgart','SC Freiburg':'Freiburg','FC Schalke 04':'Schalke 04','SC Paderborn':'Paderborn','Inter Milan':'Inter','AC Milan':'Milan','AS Roma':'Roma','Atalanta BC':'Atalanta'}
# noms relevés le 29/12/2026 : nom de l'API=nom football-data (identiques si un seul)
PLUS = {'F2':'Annecy FC=Annecy|Boulogne|Clermont|Dijon|Grenoble|Guingamp|Metz|Montpellier|Nancy|Nantes|Pau FC|Red Star|Rodez AF=Rodez|Saint Etienne=St Etienne|Sochaux|Stade Lavallois=Laval|Stade de Reims=Reims|USL Dunkerque=Dunkerque',
 'E1':'Birmingham City=Birmingham|Blackburn Rovers=Blackburn|Bolton Wanderers=Bolton|Bristol City|Burnley|Cardiff City=Cardiff|Charlton Athletic=Charlton|Derby County=Derby|Lincoln City=Lincoln|Middlesbrough|Millwall|Norwich City=Norwich|Portsmouth|Preston North End=Preston|Queens Park Rangers=QPR|Sheffield United|Southampton|Stoke City=Stoke|Swansea City=Swansea|Watford|West Bromwich Albion=West Brom|West Ham United=West Ham|Wolverhampton Wanderers=Wolves|Wrexham AFC=Wrexham',
 'SP2':'AD Ceuta FC=Ceuta|Albacete|Almería=Almeria|Andorra CF=Andorra|Burgos CF=Burgos|CD Castellón=Castellon|CD Eldense=Eldense|Celta Fortuna=Celta B|Cádiz CF=Cadiz|Córdoba=Cordoba|Girona FC=Girona|Granada CF=Granada|Las Palmas|Leganés=Leganes|Mallorca|Oviedo|Real Sociedad B=Sociedad B|Real Valladolid CF=Valladolid|SD Eibar=Eibar|Sabadell FC=Sabadell|Sporting Gijón=Sp Gijon|Tenerife',
 'D2':'1. FC Heidenheim=Heidenheim|1. FC Kaiserslautern=Kaiserslautern|1. FC Magdeburg=Magdeburg|1. FC Nürnberg=Nurnberg|Arminia Bielefeld=Bielefeld|Eintracht Braunschweig=Braunschweig|FC Energie Cottbus=Cottbus|FC St. Pauli=St Pauli|Greuther Fürth=Greuther Furth|Hannover 96=Hannover|Hertha Berlin=Hertha|Holstein Kiel|Karlsruher SC=Karlsruhe|SV Darmstadt 98=Darmstadt|VfL Bochum=Bochum|VfL Osnabrück=Osnabruck',
 'I2':'Arezzo|Ascoli|Avellino|Benevento|Carrarese|Cesena FC=Cesena|Cremonese|Empoli|Hellas Verona=Verona|Juve Stabia|Mantova|Modena|Padova|Palermo|Pisa|Sampdoria|Südtirol=Sudtirol|US Catanzaro 1929=Catanzaro|Vicenza|Virtus Entella',
 'N1':'ADO Den Haag=Den Haag|AZ Alkmaar|Ajax|Excelsior|FC Twente Enschede=Twente|FC Utrecht=Utrecht|FC Zwolle=Zwolle|Feyenoord|Fortuna Sittard=For Sittard|Go Ahead Eagles|Groningen|Heerenveen|NEC Nijmegen=Nijmegen|PSV Eindhoven|SC Cambuur=Cambuur|SC Telstar=Telstar|Sparta Rotterdam|Willem II',
 'P1':'Académico de Viseu=Academico Viseu|Alverca|Benfica|CS Maritimo=Maritimo|Casa Pia|Estoril|Famalicão=Famalicao|Moreirense FC=Moreirense|Rio Ave FC=Rio Ave|Santa Clara|Sporting Lisbon=Sp Lisbon|Vitória SC=Guimaraes',
 'B1':'Anderlecht|Charleroi|Club Brugge|Gent|KV Kortrijk=Kortrijk|KV Mechelen=Mechelen|Leuven=Oud-Heverlee Leuven|Lommel SK|RAAL La Louvière=RAAL La Louviere|Royal Antwerp=Antwerp|SK Beveren=Beveren|SV Zulte-Waregem=Waregem|Union Saint-Gilloise=St. Gilloise|Westerlo',
 'T1':'Alanyaspor|Amed SK=Amedspor|Basaksehir=Buyuksehyr|Besiktas JK=Besiktas|Erzurum BB=Erzurumspor|Eyüpspor=Eyupspor|Fenerbahce|Galatasaray|Gazişehir Gaziantep=Gaziantep|Genclerbirligi SK=Genclerbirligi|Goztepe=Goztep|Kasimpasa SK=Kasimpasa|Kocaelispor|Samsunspor|Torku Konyaspor=Konyaspor|Trabzonspor|Çaykur Rizespor=Rizespor|Çorum FK=Corum',
 'SC0':'Aberdeen|Celtic|Dundee FC=Dundee|Dundee United|Falkirk F.C.=Falkirk|Hearts|Hibernian|Kilmarnock|Motherwell|Rangers|St Johnstone|St Mirren',
 'G1':'AEK Athens=AEK|Aris Thessaloniki=Aris|Panathinaikos FC=Panathinaikos|Olympiakos Piraeus=Olympiakos|PAOK Thessaloniki=PAOK|Volos FC=Volos NFC|OFI Crete|Atromitos Athens=Atromitos'}  # Grèce : noms supposés, championnat pas encore relevé
for l, t in PLUS.items():
    for x in t.split('|'): a, _, b = x.partition('='); API.setdefault(l, []).append(a); VRAI[a] = b or a
for l in LIGUES:
    d = charger(l); eq = contexte(d, '2627', l)[0]
    if l not in GRANDS: assert eq <= set(COMPLET), (l, eq - set(COMPLET))
    noms = {v: k for k, v in calendrier(l, d)[1].items()} if LIGUES[l] else {e: COMPLET[e] for e in eq}; r = c.relier(set(API[l]), noms)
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
    # calendrier gratuit : gardé 20 h, puis 7 jours en cas de panne
    os.environ['ODDS_API_KEY'] = 'essai'; c.demander = lambda l, q: n.append(q) or FAUX; k = c.calendrier('E0', E, T(0)); assert n[-1] == 'events' and [x[:2] for x in k] == [('Everton','Man City'),('Hull','Leeds')] and f'{k[0][2]:%H:%M}' == '21:15'
    assert len(c.lire('E0', E, T(0))) == 2; c.demander = lambda l, q='odds': None; assert len(c.calendrier('E0', E, T(100))) == 2 and c.calendrier('E0', E, T(200)) == []; print('calendrier : ok')
    # suivi
    import suivi; now = T(6); b = lambda dom, t, k, h=20: dict(ligue='E0', date='2026-12-29', dom=dom, ext='X', type=t, choix=k, proba=.7, cote=1.5, book='PMU', envoi=T(h-6))
    s = suivi.inscrire(pd.DataFrame(columns=suivi.COLS), [b('A','R','1'), b('A','B','O25'), b('B','R','N2'), b('Z','R','1', 11)], now); s = suivi.inscrire(s, [b('A','R','2')], now); assert list(s.choix) == ['1','O25','N2']
    s = suivi.regler(s, {('E0','A','X'): [(pd.Timestamp('2026-08-29'), 0, 3), (pd.Timestamp('2026-12-29'), 1, 0)], ('E0','B','X'): [(pd.Timestamp('2027-01-20'), 1, 1)]}); assert list(s.statut) == ['gagne','perdu','annule']; s.statut = 'attente'; assert set(suivi.regler(s, {('E0','A','X'): [(pd.Timestamp('2026-08-29'), 0, 3)]}).statut) == {'attente'}; print('suivi : ok')
