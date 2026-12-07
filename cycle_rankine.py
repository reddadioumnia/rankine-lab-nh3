"""Rankine NH3 pur, PR analytique + bilans auxiliaires stationnaires. SI interne."""
from dataclasses import dataclass, asdict
from functools import lru_cache
import math
import numpy as np
from scipy.integrate import quad
from scipy.optimize import brentq

R=8.314462618; M=0.01703052; TC=405.4; PC=11353000.; OMEGA=.256
K=.37464+1.54226*OMEGA-.26992*OMEGA**2
A0=.45724*R**2*TC**2/PC; B0=.07780*R*TC/PC
T0=298.15; P0=101325.; SQ=math.sqrt(2)
# Capacités sécantes aux points DWSIM, kJ/(kg K), et eau liquide pure.
CP_HOT= (2544.0981014862-2537.0420874745)/(25-23.434163322347)
CP_MIX= (1916.9834837034-1881.80431135678)/(7.043282042771-5)
CP_WATER=4.20
RHO_PUMP_REF=623.04629331144  # kg/m³, courant 3 DWSIM
SCENARIOS=('Référence DWSIM','Eau profonde pure')
@dataclass(frozen=True)
class Inputs:
    scenario:str=SCENARIOS[0]
    m_nh3:float=1.
    p_high:float=8.5461659325
    p_low:float=6.1314493275
    eta_t:float=75.
    eta_p:float=75.
    t_hot:float=25.
    m_hot:float=180.7714591
    t_cold:float=5.
    m_cold:float=35.3563789201158

# Bornes numériques du modèle, non certification d'équipements.
FIELDS={
 'm_nh3':('Débit NH₃','kg/s',.05,5.,.05),
 'p_high':('Pression haute absolue','bar(a)',4.,15.,.1),
 'p_low':('Pression basse absolue','bar(a)',2.,12.,.1),
 'eta_t':('Rendement isentropique turbine','%',20.,100.,1.),
 'eta_p':('Rendement hydraulique pompe','%',20.,100.,1.),
 't_hot':('Température surface entrée','°C',10.,40.,.5),
 'm_hot':('Débit surface','kg/s',10.,1000.,5.),
 't_cold':('Température profondeur entrée','°C',1.,20.,.5),
 'm_cold':('Débit profondeur','kg/s',5.,500.,5.)}

def validate(p):
    if p.scenario not in SCENARIOS: raise ValueError('Scénario inconnu.')
    for k,(label,unit,lo,hi,_) in FIELDS.items():
        v=getattr(p,k)
        if not math.isfinite(v) or not lo<=v<=hi: raise ValueError(f'{label} : valeur attendue entre {lo} et {hi} {unit}.')
    if p.p_high<=p.p_low: raise ValueError('La pression haute doit dépasser la pression basse.')
    if p.t_hot<=p.t_cold: raise ValueError('La source chaude doit être plus chaude que la source froide.')

def cp_ig(t):
    # ChemSep équation 16, coefficients XML en J/kmol/K -> J/mol/K
    return (33239+math.exp(-913.64/t+10.802+.00021047*t-4.1739e-8*t*t))/1000

@lru_cache(maxsize=16384)
def ideal(t):
    return quad(cp_ig,T0,t)[0],quad(lambda x:cp_ig(x)/x,T0,t)[0]

def roots(t,p):
    f=1+K*(1-math.sqrt(t/TC)); a=A0*f*f; da=-A0*f*K/math.sqrt(t*TC)
    A=a*p/(R*t)**2; B=B0*p/(R*t)
    z=sorted(float(x.real) for x in np.roots([1.,B-1,A-3*B*B-2*B,-A*B+B*B+B**3]) if abs(x.imag)<1e-8 and x.real>B)
    return z,a,da,A,B

def lnphi(z,A,B):
    return z-1-math.log(z-B)-A/(2*SQ*B)*math.log((z+(1+SQ)*B)/(z+(1-SQ)*B))

def prop(t,p,phase):
    zs,a,da,A,B=roots(t,p)
    if not zs: raise ValueError('PR : aucune racine physique.')
    z=zs[0] if phase=='L' else zs[-1]
    L=math.log((z+(1+SQ)*B)/(z+(1-SQ)*B)); hi,si=ideal(t)
    h=(hi+R*t*(z-1)+(t*da-a)/(2*SQ*B0)*L)/M/1000
    s=(si-R*math.log(p/P0)+R*math.log(z-B)+da/(2*SQ*B0)*L)/M/1000
    return h,s,z*R*t/p/M

@lru_cache(maxsize=512)
def sat(p):
    # Recherche des deux racines stables coexistantes, égalité de fugacité.
    def diff(t):
        z,_,_,A,B=roots(t,p)
        if len(z)<3: return None
        return lnphi(z[0],A,B)-lnphi(z[-1],A,B)
    prev=None
    # Zone de pression du cycle et du dôme affiché (0.3–65 bar).
    for t in np.linspace(195.,405.2,420):
        d=diff(float(t))
        if d is None: prev=None; continue
        if prev and prev[1]*d<=0:
            ts=brentq(diff,prev[0],float(t),xtol=1e-9)
            return ts,prop(ts,p,'L'),prop(ts,p,'V')
        prev=(float(t),d)
    raise ValueError(f'PR : saturation introuvable à {p/1e5:.4f} bar.')

def state(t,p,h,s,phase,x=None):
    return {'T_C':t-273.15,'P_bar_abs':p/1e5,'h_kJ_kg':h,'s_kJ_kgK':s,'phase':phase,'x_vapeur':x}

def saturated(p,x):
    t,l,v=sat(p); return state(t,p,l[0]+x*(v[0]-l[0]),l[1]+x*(v[1]-l[1]),'Liquide saturé' if x==0 else 'Vapeur saturée' if x==1 else 'Diphasique',x)

def flash(p,target,mode):
    t,l,v=sat(p); j=0 if mode=='h' else 1
    if l[j]<=target<=v[j]: return saturated(p,(target-l[j])/(v[j]-l[j]))
    phase='L' if target<l[j] else 'V'; lo,hi=(195.,t) if phase=='L' else (t,500.)
    try: tt=brentq(lambda tt:prop(tt,p,phase)[j]-target,lo,hi,xtol=1e-9)
    except ValueError as e: raise ValueError(f'Flash P-{mode} hors domaine ({p/1e5:.3f} bar).') from e
    h,s,_=prop(tt,p,phase)
    return state(tt,p,h,s,'Liquide comprimé' if phase=='L' else 'Vapeur surchauffée')

def simuler(p=None,**kwargs):
    if p is None: p=Inputs(**kwargs)
    elif kwargs: raise ValueError('Fournir Inputs ou des paramètres nommés, pas les deux.')
    validate(p); ph=p.p_high*1e5; pl=p.p_low*1e5; m=p.m_nh3
    a=saturated(ph,1.); c=saturated(pl,0.)
    bs=flash(pl,a['s_kJ_kgK'],'s')
    b=flash(pl,a['h_kJ_kg']-p.eta_t/100*(a['h_kJ_kg']-bs['h_kJ_kg']),'h')
    # Pompe liquide incompressible, densité locale DWSIM, flash P-h PR.
    d=flash(ph,c['h_kJ_kg']+(ph-pl)/(RHO_PUMP_REF*(p.eta_p/100)*1000),'h')
    h=lambda st:st['h_kJ_kg']; wt=m*(h(a)-h(b)); wp=m*(h(d)-h(c)); qin=m*(h(a)-h(d)); qout=m*(h(b)-h(c)); net=wt-wp
    if min(wt,wp,qin,qout)<=0: raise ValueError('Cycle non moteur ou charge non positive.')
    cp_c=CP_MIX if p.scenario==SCENARIOS[0] else CP_WATER
    cp_h=CP_HOT # même modèle surface pour les deux cas
    hot_out=p.t_hot-qin/(p.m_hot*cp_h); cold_out=p.t_cold+qout/(p.m_cold*cp_c)
    gaps={'HX-2 chaud entrée / NH₃ sortie':p.t_hot-a['T_C'],'HX-2 chaud sortie / NH₃ entrée':hot_out-d['T_C'],'HX-3 NH₃ entrée / froid sortie':b['T_C']-cold_out,'HX-3 NH₃ sortie / froid entrée':c['T_C']-p.t_cold}
    warnings=[]
    if abs(c['T_C']-10)>5: warnings.append('Pompe : densité liquide constante extrapolée à plus de 5 K du point de référence.')
    pump_entropy_ok=d['s_kJ_kgK']>=c['s_kJ_kgK']-1e-8
    if not pump_entropy_ok: warnings.append('Pompe : entropie PR décroissante avec la densité imposée ; approximation hybride incompatible avec une pompe adiabatique à ce point.')
    if p.scenario==SCENARIOS[0] and (abs(p.t_cold-5)>1 or abs(cold_out-7.04328)>1): warnings.append('Mélange profond : hors voisinage local conseillé (entrée 4–6 °C, sortie 6,04–8,04 °C). Cp équivalent extrapolé, résultats non validés.')
    if not 20<=hot_out<=30 or not 20<=p.t_hot<=30: warnings.append('Surface : Cp sécant extrapolé hors 20–30 °C, résultat indicatif.')
    if p.scenario==SCENARIOS[1] and not 0<=cold_out<=40: warnings.append('Eau pure : sortie hors domaine liquide 0–40 °C retenu.')
    states={k:{**v,'m_kg_s':m} for k,v in zip(['1','2','3','4','1A'],[a,b,c,d,a])}
    return {'inputs':asdict(p),'states':states,'wt_kW':wt,'wp_kW':wp,'net_kW':net,'eta_pct':100*net/qin,'qin_kW':qin,'qout_kW':qout,'hot_out_C':hot_out,'cold_out_C':cold_out,'residual_kW':qin-qout-net,'gaps_K':gaps,'min_gap_K':min(gaps.values()),'feasible':min(gaps.values())>0,'pump_entropy_ok':pump_entropy_ok,'warnings':warnings,'cp_hot':cp_h,'cp_cold':cp_c}

@lru_cache(maxsize=1)
def dome():
    rows=[]
    for p in np.geomspace(.3e5,90e5,90):
        try:
            t,l,v=sat(float(p)); rows.append((t-273.15,l[1],v[1]))
        except ValueError: continue
    # fermeture au point critique PR (racine unique approximativement)
    h,s,v=prop(TC,PC,'L'); rows.append((TC-273.15,s,s))
    return rows
