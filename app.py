"""Interface Streamlit FR — lancer python -m streamlit run app.py."""
from dataclasses import asdict, replace
from pathlib import Path
import json, math
import numpy as np
import pandas as pd
import streamlit as st
from cycle_rankine import Inputs, FIELDS, SCENARIOS, simuler, CP_HOT, CP_MIX, CP_WATER, RHO_PUMP_REF
from visuals import flowsheet, ts_diagram, sensitivity_plot

st.set_page_config(page_title='Rankine Lab | NH₃',page_icon='🌊',layout='wide')
BASE=Path(__file__).resolve().parent
REF=json.loads((BASE/'source/reference.json').read_text(encoding='utf-8'))
METRICS={'wt_kW':('Puissance turbine','kW'),'wp_kW':('Puissance pompe','kW'),'net_kW':('Puissance nette NH₃','kW'),'eta_pct':('Rendement thermique','%'),'qin_kW':('Charge évaporateur HX-2','kW'),'qout_kW':('Charge condenseur HX-3','kW'),'hot_out_C':('Sortie surface','°C'),'cold_out_C':('Sortie profondeur','°C'),'min_gap_K':('Écart terminal minimal','K'),'residual_kW':('Résidu énergétique','kW')}
STATE_LABELS={'T_C':'T (°C)','P_bar_abs':'P (bar abs.)','m_kg_s':'Débit (kg/s)','h_kJ_kg':'h (kJ/kg)','s_kJ_kgK':'s (kJ/kg/K)','phase':'Phase','x_vapeur':'Titre vapeur (kg/kg)'}

def csv_download(label,df,name,key):
    st.download_button(label,df.to_csv(index=False).encode('utf-8-sig'),file_name=name,mime='text/csv',key=key)

def format_df(df):
    return df.style.format(precision=6,na_rep='—')

def states_df(r):
    return pd.DataFrame([{'Courant':k,**{label:v.get(key) for key,label in STATE_LABELS.items()}} for k,v in r['states'].items()])

def metric_df(r):
    return pd.DataFrame([{'Indicateur':label,'Unité':u,'Valeur':r[k]} for k,(label,u) in METRICS.items()])

def reset():
    for k,v in asdict(Inputs()).items(): st.session_state['in_'+k]=v
    st.session_state.pop('result',None); st.session_state.pop('error',None); st.session_state.pop('sweep',None)
    st.session_state['run_reset']=True

for k,v in asdict(Inputs()).items():
    if 'in_'+k not in st.session_state: st.session_state['in_'+k]=v
st.title('Rankine Lab · NH₃')
st.caption('SIMULATION DE PROCÉDÉS / OTEC  •  Peng–Robinson  •  Régime stationnaire')
with st.sidebar:
    st.header('Configuration')
    view=st.radio('Navigation',['Simulation','Comparaison','Sensibilité','Hypothèses'])
    st.button('Restaurer le cas DWSIM',on_click=reset,use_container_width=True)
    scenario=st.selectbox('Scénario',SCENARIOS,key='in_scenario')
    values={}
    for section,keys in [('Boucle ammoniac',['m_nh3','p_high','p_low','eta_t','eta_p']),('Source chaude',['t_hot','m_hot']),('Source froide',['t_cold','m_cold'])]:
        with st.expander(section,expanded=section=='Boucle ammoniac'):
            for k in keys:
                label,u,lo,hi,step=FIELDS[k]; ref=getattr(Inputs(),k)
                values[k]=st.number_input(f'{label} ({u})',min_value=float(lo),max_value=float(hi),step=float(step),format='%.8f' if k.startswith('p_') else '%.5f',key='in_'+k,help=f'Bornes numériques : {lo}–{hi} {u}. Référence : {ref:.8g} {u}.')
    p=Inputs(scenario=scenario,**values)
    run=st.button('Simuler',type='primary',use_container_width=True)
    st.caption('Toutes les entrées modifiables sont utilisées dans les équations. Les pressions sont absolues.')
if run or st.session_state.pop('run_reset',False) or ('result' not in st.session_state and 'error' not in st.session_state):
    try:
        with st.spinner('Calcul PR et bilans…'): st.session_state.result=simuler(p)
        st.session_state.pop('error',None); st.session_state.pop('sweep',None)
    except (ValueError,ArithmeticError,RuntimeError,np.linalg.LinAlgError) as e:
        st.session_state.error=str(e); st.session_state.pop('result',None); st.session_state.pop('sweep',None)
r=st.session_state.get('result')
if 'error' in st.session_state: st.error('Simulation non exécutée : '+st.session_state.error)
if r and asdict(p)!=r['inputs']: st.info('Paramètres édités mais non simulés. Les résultats affichés correspondent au dernier calcul. Cliquez sur Simuler.')
if r: st.caption('Dernier calcul : '+r['inputs']['scenario'])

def status(r):
    if not r['feasible']:
        bad=' ; '.join(f'{k} : {v:.4f} K' for k,v in r['gaps_K'].items() if v<=0)
        st.error('Thermiquement irréalisable pour les conditions imposées — '+bad+'. Résultats théoriques conservés.')
    else: st.success('Les quatre écarts terminaux sont strictement positifs. Ce contrôle ne valide pas le pincement interne ni le dimensionnement.')
    for warning in r['warnings']: st.warning(warning)
    st.warning('Aspiration de pompe : liquide saturé, NPSH non vérifié. Puissance nette hors auxiliaires et génératrice.')

if view=='Simulation' and r:
    status(r)
    a,b,c,d=st.columns(4)
    a.metric('Puissance nette NH₃',f'{r["net_kW"]:.3f} kW'); b.metric('Rendement thermique',f'{r["eta_pct"]:.4f} %'); c.metric('Turbine brute',f'{r["wt_kW"]:.3f} kW'); d.metric('Pompe absorbée',f'{r["wp_kW"]:.4f} kW')
    st.subheader('01 / Schéma du procédé')
    left,right=st.columns([2,1]);
    with left: st.plotly_chart(flowsheet(r),use_container_width=True,key='flow')
    with right:
        choice=st.selectbox('Inspecter un équipement ou un courant',['X-1','HX-3','PUMP-1','HX-2','R-1','1','2','3','4','1A','SURFACE WATER IN','SURFACE WATER OUT','DEPTH WATER IN','DEPTH WATER OUT'])
        if choice in r['states']:
            st.dataframe(format_df(pd.DataFrame([{'Paramètre':label,'Valeur':str(r['states'][choice].get(key,'—'))} for key,label in STATE_LABELS.items()])),hide_index=True,use_container_width=True)
        elif choice in REF['equipment']:
            desc={'X-1':{'Puissance kW':r['wt_kW'],'Rendement %':r['inputs']['eta_t'],'Pression sortie bar(a)':r['inputs']['p_low']},'PUMP-1':{'Puissance kW':r['wp_kW'],'Rendement %':r['inputs']['eta_p'],'Masse volumique imposée kg/m³':RHO_PUMP_REF},'HX-2':{'Charge kW':r['qin_kW'],'Sortie auxiliaire °C':r['hot_out_C']},'HX-3':{'Charge kW':r['qout_kW'],'Sortie auxiliaire °C':r['cold_out_C']},'R-1':{'Fermeture analytique':'1A = 1','Résidu massique kg/s':0.}}[choice]
            st.write(desc)
            with st.expander('Données DWSIM archivées, non réglables'): st.json(REF['equipment'][choice])
        else:
            hot=choice.startswith('SURFACE'); out=choice.endswith('OUT'); i=r['inputs']; temp=r['hot_out_C' if hot else 'cold_out_C'] if out else i['t_hot' if hot else 't_cold']
            st.write({'Température °C':temp,'Débit kg/s':i['m_hot' if hot else 'm_cold'],'Pression absolue bar':1.01325,'Cp équivalent kJ/kg/K':r['cp_hot' if hot else 'cp_cold'],'NH₃ fraction molaire':0 if hot or i['scenario']==SCENARIOS[1] else .5})
            st.caption('Enthalpie absolue, entropie et phase auxiliaires non calculées par le modèle Cp.')
    st.subheader('02 / États thermodynamiques'); df=states_df(r); st.dataframe(format_df(df),hide_index=True,use_container_width=True)
    st.caption('Titre vapeur défini à saturation ou en diphasique ; pour NH₃ pur, titre massique = fraction molaire. — : non défini.')
    st.subheader('03 / Diagramme T–s'); st.plotly_chart(ts_diagram(r),use_container_width=True,key='ts'); st.caption('Dôme PR échantillonné de 0,3 à 90 bar, fermeture au point critique ; segments du cycle interpolés linéairement entre les états, non trajectoires résolues.')
    st.subheader('04 / Bilan énergétique et écarts terminaux')
    l,h=st.columns(2)
    with l: st.dataframe(format_df(metric_df(r)),hide_index=True,use_container_width=True); st.latex(r'R=Q_{evap}-Q_{cond}-(W_t-W_p)'); st.caption('Résidu de fermeture interne, pas une validation indépendante du modèle.')
    with h:
        st.dataframe(format_df(pd.DataFrame([{'Écart terminal contre-courant':k,'ΔT (K)':v,'Contrôle':'OK' if v>0 else 'NOK'} for k,v in r['gaps_K'].items()])),hide_index=True,use_container_width=True)
        st.caption('Aucun pincement interne calculé. Aire et coefficient U ne contraignent pas le modèle.')
    st.subheader('05 / Export CSV'); a,b,c=st.columns(3)
    with a: csv_download('Paramètres',pd.DataFrame([r['inputs']]),'parametres.csv','input_csv')
    with b: csv_download('États NH₃',df,'etats.csv','states_csv')
    with c: csv_download('Résultats',pd.concat([metric_df(r),pd.DataFrame([{'Indicateur':k,'Unité':'K','Valeur':v} for k,v in r['gaps_K'].items()]),pd.DataFrame([{'Indicateur':'Écarts terminaux positifs','Valeur':r['feasible']},{'Indicateur':'Entropie pompe compatible','Valeur':r['pump_entropy_ok']},{'Indicateur':'Avertissements','Valeur':' | '.join(r['warnings'])}])],ignore_index=True),'resultats.csv','metrics_csv')
elif view=='Comparaison' and r:
    st.subheader('Python / DWSIM archivé')
    if r['inputs']!=asdict(Inputs()): st.warning('Le dernier calcul ne correspond pas au cas nominal DWSIM ; les écarts incluent les changements de scénario ou de paramètres, pas seulement l’erreur du modèle.')
    rows=[]
    for k,(label,u) in METRICS.items():
        x=r[k]; y=REF['metrics'][k]; rows.append({'Indicateur':label,'Unité':u,'Python':x,'DWSIM':y,'Écart absolu':abs(x-y),'Écart signé':x-y,'Écart relatif signé (%)':100*(x-y)/y if k not in ['hot_out_C','cold_out_C','residual_kW'] and abs(y)>1e-9 else None})
    df=pd.DataFrame(rows); st.dataframe(format_df(df),hide_index=True,use_container_width=True); csv_download('Exporter comparaison',df,'comparaison.csv','compare_csv')
    st.caption('Écart relatif non affiché pour températures Celsius (zéro arbitraire) et résidu quasi nul.')
    rows=[]
    for k,v in r['states'].items():
        y=REF['streams'][k]
        for prop,label in STATE_LABELS.items():
            if prop=='phase': continue
            x=v[prop]; yy=y['x_vapeur_molaire' if prop=='x_vapeur' else prop]; rows.append({'Courant':k,'Propriété':label,'Python':x,'DWSIM':yy,'Écart absolu':abs(x-yy) if x is not None else None,'Écart relatif signé (%)':100*(x-yy)/yy if x is not None and prop in ['P_bar_abs','m_kg_s'] and yy!=0 else None})
    sdf=pd.DataFrame(rows); st.dataframe(format_df(sdf),hide_index=True,use_container_width=True); csv_download('Exporter comparaison des états',sdf,'comparaison_etats.csv','compare_states')
    st.caption('h et s comparés en absolu à titre indicatif : conventions de référence à confirmer. Titre non défini hors saturation ; DWSIM indique une fraction vapeur nulle pour le liquide comprimé.')
elif view=='Sensibilité' and r:
    st.subheader('Balayage paramétrique')
    st.caption('Base = dernier cas simulé. Un seul paramètre varie ; aucune optimisation ni résolution de dimensionnement.')
    k=st.selectbox('Paramètre',list(FIELDS),format_func=lambda k:FIELDS[k][0]); label,u,lo,hi,step=FIELDS[k]; base=r['inputs'][k]
    with st.form('sensitivity'):
        a,b,c=st.columns(3)
        start=a.number_input(f'Minimum ({u})',min_value=float(lo),max_value=float(hi),value=float(max(lo,.7*base)),key='min_'+k)
        end=b.number_input(f'Maximum ({u})',min_value=float(lo),max_value=float(hi),value=float(min(hi,1.3*base)),key='max_'+k)
        n=c.number_input('Nombre de points',min_value=2,max_value=100,value=21,step=1)
        submit=st.form_submit_button('Calculer le balayage',type='primary')
    if submit:
        if end<=start: st.error('Le maximum doit être supérieur au minimum.'); st.session_state.pop('sweep',None)
        else:
            from analysis_tools import sweep
            with st.spinner('Calcul des points…'): st.session_state.sweep={'key':k,'rows':sweep(Inputs(**r['inputs']),k,start,end,n)}
    sr=st.session_state.get('sweep')
    if sr:
        metric=st.selectbox('Indicateur à tracer',['net_kW','eta_pct','min_gap_K'],format_func=lambda k:METRICS[k][0]); rows=sr['rows']; lab,unit,*_=FIELDS[sr['key']]; ml,mu=METRICS[metric]
        st.plotly_chart(sensitivity_plot(rows,metric,f'{lab} ({unit})',f'{ml} ({mu})'),use_container_width=True,key='sensitivity_plot'); df=pd.DataFrame(rows); st.dataframe(format_df(df),hide_index=True,use_container_width=True); csv_download('Exporter le balayage',df,'sensibilite.csv','sweep_csv')
        st.caption('Les erreurs de validation/propriétés sont listées dans le tableau et la courbe est interrompue à ces points.')
elif view=='Hypothèses':
    st.subheader('Modèle, domaine et traçabilité')
    st.markdown((BASE/'MODELE.md').read_text(encoding='utf-8'))
    st.dataframe(pd.DataFrame([{'Paramètre':label,'Unité':u,'Min':lo,'Max':hi,'Référence':getattr(Inputs(),k)} for k,(label,u,lo,hi,_) in FIELDS.items()]),hide_index=True,use_container_width=True)
    st.download_button('Rapport original FOSSEE', (BASE/'source/Abstract_2.pdf').read_bytes(),'Abstract_2.pdf','application/pdf')
    st.download_button('Flowsheet DWSIM original',(BASE/'source/COMPLETE_FLOWSHEET.dwxmz').read_bytes(),'COMPLETE_FLOWSHEET.dwxmz','application/octet-stream')
    st.caption('DWSIM archivé : '+REF['version']+' — '+REF['property_package'])
elif not r:
    st.info('Corrigez les entrées et cliquez sur Simuler pour afficher cette vue.')
