"""Suivi de paris fictifs (mise de 1). Un pari est inscrit avant le coup d'envoi, à la première cote
retenue, et n'est plus jamais modifié ensuite : seul son résultat est ajouté."""
import os
import pandas as pd
from modele import ICI
FICHIER = f'{ICI}/suivi.csv'
COLS = ['pris_le','ligue','date','dom','ext','issue','cote','book','juste','proba','statut','gain']

def lire():
    if not os.path.exists(FICHIER): return pd.DataFrame(columns=COLS)
    return pd.read_csv(FICHIER, dtype={'date': str, 'statut': str})

def inscrire(s, nouveaux, now):
    """nouveaux : dicts ligue, date, dom, ext, issue, cote, juste, proba, envoi (heure du coup d'envoi)."""
    vus = set(zip(s.ligue, s.dom, s.ext, s.issue)); L = []
    for n in nouveaux:
        if n['envoi'] > now and (n['ligue'], n['dom'], n['ext'], n['issue']) not in vus:
            L.append({**{k: n[k] for k in COLS if k in n}, 'pris_le': f'{now:%Y-%m-%d %H:%M}', 'statut': 'attente', 'gain': 0.0})
    return s if not L else pd.DataFrame(s.to_dict('records') + L, columns=COLS)

def regler(s, res):
    """res : {(ligue, dom, ext): (date, buts dom, buts ext)} de la saison en cours."""
    s = s.copy()
    for i, r in s[s.statut == 'attente'].iterrows():
        x = res.get((r.ligue, r.dom, r.ext))
        if x is None: continue
        if abs((x[0] - pd.Timestamp(r.date)).days) > 3: s.loc[i, ['statut','gain']] = ['annule', 0.0]; continue  # match reporté : mise rendue
        ok = (0 if x[1] > x[2] else 1 if x[1] == x[2] else 2) == r.issue
        s.loc[i, ['statut','gain']] = ['gagne', round(r.cote-1, 2)] if ok else ['perdu', -1.0]
    return s
