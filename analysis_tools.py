"""Balayage indépendant de l'interface."""
from dataclasses import replace
import numpy as np
from cycle_rankine import FIELDS, simuler

def sweep(p,k,start,end,n):
    if k not in FIELDS or not 2<=n<=100 or end<=start: raise ValueError('Balayage invalide.')
    rows=[]
    for x in np.linspace(start,end,n):
        row={'valeur':float(x)}
        try:
            r=simuler(replace(p,**{k:float(x)})); bad=[f'{a}: {b:.4f} K' for a,b in r['gaps_K'].items() if b<=0]
            row.update({k:r[k] for k in ['net_kW','eta_pct','min_gap_K','residual_kW']},statut='Irréalisable' if bad else 'Hors validité / pompe' if r['warnings'] else 'OK',diagnostic=' | '.join(bad+r['warnings']))
        except (ValueError,ArithmeticError,RuntimeError,np.linalg.LinAlgError) as e:
            row.update(statut='Erreur',diagnostic=str(e),net_kW=None,eta_pct=None,min_gap_K=None,residual_kW=None)
        rows.append(row)
    return rows
