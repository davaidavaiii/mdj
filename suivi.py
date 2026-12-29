"""Suivi des choix du site. Les deux choix d'un match sont inscrits le jour même, avant le coup d'envoi,
puis ne changent plus : seul le résultat est ajouté."""
import os
import pandas as pd
from modele import ICI
from choix import gagne
FICHIER = f'{ICI}/suivi.csv'
COLS = ['pris_le','ligue','date','dom','ext','type','choix','proba','cote','book','statut']

def lire():
    if not os.path.exists(FICHIER): return pd.DataFrame(columns=COLS)
    return pd.read_csv(FICHIER, dtype={'date': str, 'choix': str, 'book': str, 'statut': str})

def inscrire(s, nouveaux, now):
    vus = set(zip(s.ligue, s.date, s.dom, s.ext, s.type))
    L = [{**{k: n.get(k) for k in COLS}, 'pris_le': f'{now:%Y-%m-%d %H:%M}', 'statut': 'attente'} for n in nouveaux
         if n['envoi'] > now and (n['ligue'], n['date'], n['dom'], n['ext'], n['type']) not in vus]
    return s if not L else pd.DataFrame(s.to_dict('records') + L, columns=COLS)

def regler(s, res):
    """res : {(ligue, dom, ext): [(date, buts dom, buts ext), ...]} de la saison en cours (certains championnats rejouent la même affiche)."""
    s = s.copy()
    for i, r in s[s.statut == 'attente'].iterrows():
        x = res.get((r.ligue, r.dom, r.ext))
        if not x: continue
        x = min(x, key=lambda v: abs(v[0] - pd.Timestamp(r.date)))
        if (pd.Timestamp(r.date) - x[0]).days > 3: continue  # seul un ancien match de la même affiche est connu
        s.loc[i, 'statut'] = 'annule' if abs((x[0] - pd.Timestamp(r.date)).days) > 3 else 'gagne' if gagne(r.choix, x[1], x[2]) else 'perdu'
    return s
