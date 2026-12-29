"""Choix par match : un pari « résultat » et un pari « buts », avec leur probabilité.
Les probabilités partent des cotes du marché quand elles existent ; le nombre de buts attendu de chaque
équipe est alors recalé pour les reproduire, ce qui donne tous les autres marchés (over 1,5, etc.)."""
import numpy as np
from scipy.optimize import least_squares
from scipy.stats import poisson
N = 11; I, J = np.indices((N, N)); TOT = I + J
def matrice(l1, l2, rho):
    M = np.outer(poisson.pmf(range(N), l1), poisson.pmf(range(N), l2))
    M[0,0] *= 1-l1*l2*rho; M[0,1] *= 1+l1*rho; M[1,0] *= 1+l2*rho; M[1,1] *= 1-rho
    return M / M.sum()
def caler(l1, l2, rho, q=None, over=None):
    """Ajuste (l1, l2) aux probabilités 1N2 du marché `q` et de plus de 2,5 buts `over`."""
    if q is None and over is None: return matrice(l1, l2, rho)
    def f(x):
        M = matrice(*np.exp(x), rho); r = []
        if q is not None: r += [np.tril(M,-1).sum()-q[0], np.triu(M,1).sum()-q[2]]
        r.append(M[TOT>2].sum()-over if over is not None else .15*(np.log(np.exp(x).sum())-np.log(l1+l2)))
        return r
    return matrice(*np.exp(least_squares(f, np.log([l1, l2])).x), rho)
# code : (test sur le score, libellé). {h} et {a} sont les équipes.
MARCHES = {'1': (lambda h, a: h > a, 'Victoire {h}'), 'N': (lambda h, a: h == a, 'Match nul'), '2': (lambda h, a: h < a, 'Victoire {a}'),
    '1N': (lambda h, a: h >= a, '{h} gagne ou nul'), 'N2': (lambda h, a: h <= a, '{a} gagne ou nul'),
    'O15': (lambda h, a: h+a > 1, 'Plus de 1,5 but'), 'O25': (lambda h, a: h+a > 2, 'Plus de 2,5 buts'), 'O35': (lambda h, a: h+a > 3, 'Plus de 3,5 buts'),
    'U25': (lambda h, a: h+a < 3, 'Moins de 2,5 buts'), 'U35': (lambda h, a: h+a < 4, 'Moins de 3,5 buts'),
    'BO': (lambda h, a: (h > 0) & (a > 0), 'Les deux équipes marquent'), 'BN': (lambda h, a: (h == 0) | (a == 0), 'Une équipe ne marque pas')}
def probas(M, q=None):
    p = {k: float(M[f(I, J)].sum()) for k, (f, _) in MARCHES.items()}
    if q is not None: p.update({'1': q[0], 'N': q[1], '2': q[2], '1N': q[0]+q[1], 'N2': q[1]+q[2]})
    return {k: float(v) for k, v in p.items()}
def ensemble(M, p, codes):
    """Chance que plusieurs paris du même match passent ensemble : ils sont liés, on ne multiplie pas simplement."""
    Z = [MARCHES[k][0](I, J) for k in codes]; q = np.prod([M[z].sum() for z in Z]); P = [p[k] for k in codes]
    return float(min(M[np.logical_and.reduce(Z)].sum()/q*np.prod(P), *P))
def choisir(p):
    """Résultat : le favori s'il dépasse 55 %, sinon favori ou nul. Buts : +2,5 si c'est net (58 %), sinon le plus sûr de +1,5 / -3,5.
    -2,5 n'est jamais choisi : annoncé à 62 %, il ne passait que 57 % du temps (test_choix.py, 2024-25 à 2026-27)."""
    f = '1' if p['1'] >= p['2'] else '2'
    r = f if p[f] >= .55 else {'1': '1N', '2': 'N2'}[f]
    b = 'O25' if p['O25'] >= .58 else max(('O15', 'U35'), key=p.get)
    return r, b
def gagne(code, h, a): return bool(MARCHES[code][0](h, a))
