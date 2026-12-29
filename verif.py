import json,os,urllib.request,urllib.parse,urllib.error
K=os.environ['ODDS_API_KEY']; B='https://api.the-odds-api.com/v4/sports'
def g(p,**q):
    try:
        with urllib.request.urlopen(f'{B}{p}?'+urllib.parse.urlencode(dict(apiKey=K,**q)),timeout=30) as r: return json.load(r),r.headers.get('x-requests-last'),r.headers.get('x-requests-remaining')
    except urllib.error.HTTPError as e: return None,f'HTTP {e.code}',None
s,c,r=g('',all='true'); print('SPORTS cout',c,'reste',r); print([(x['key'],x['active']) for x in s if x['group']=='Soccer'])
L=dict(F1='france_ligue_one',E0='epl',SP1='spain_la_liga',D1='germany_bundesliga',I1='italy_serie_a',F2='france_ligue_two',E1='efl_champ',SP2='spain_segunda_division',D2='germany_bundesliga2',I2='italy_serie_b',N1='netherlands_eredivisie',P1='portugal_primeira_liga',B1='belgium_first_div',T1='turkey_super_league',G1='greece_super_league',SC0='spl')
FR='winamax_fr,betclic_fr,unibet_fr,pmu_fr,netbet_fr'; EU='pinnacle,marathonbet,onexbet,williamhill,betsson'
for l,k in L.items():
    e,c,r=g(f'/soccer_{k}/events')
    if e is None: print(l,k,c); continue
    print(l,'events cout',c,'reste',r,len(e),(e[0]['commence_time'],e[-1]['commence_time']) if e else '',sorted({n for x in e for n in (x['home_team'],x['away_team'])}))
    if l in ('F1','E0','SP1','D1','I1') or not e: continue
    o,c,r=g(f'/soccer_{k}/odds',bookmakers=EU+','+FR,markets='h2h,totals')
    if o is None: print('  odds',c); continue
    n={}
    for x in o:
        for b in x['bookmakers']:
            for m in b['markets']: n[b['key'],m['key']]=n.get((b['key'],m['key']),0)+1
    print('  odds cout',c,'reste',r,len(o),'matchs',{f'{a} {b}':v for (a,b),v in sorted(n.items())})
