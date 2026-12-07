"""Extrait les résultats archivés (ne relance pas DWSIM)."""
from pathlib import Path
import csv, json, zipfile, xml.etree.ElementTree as ET
BASE=Path(__file__).resolve().parent/'source'
def extract():
    with zipfile.ZipFile(BASE/'COMPLETE_FLOWSHEET.dwxmz') as z:
        r=ET.fromstring(z.read(next(n for n in z.namelist() if n.endswith('.xml'))))
    tags={x.findtext('Name'):x.findtext('Tag') for x in r.find('GraphicObjects')}
    obj={tags[o.findtext('Name')]:o for o in r.find('SimulationObjects')}
    streams={}
    for tag,o in obj.items():
        if not o.findtext('Type').endswith('MaterialStream'): continue
        phase=o.find('Phases/Phase[ID="0"]'); p=phase.findall('Properties')[-1]
        vapor=o.find('Phases/Phase[ID="2"]').findall('Properties')[-1]
        streams[tag]={'T_C':float(p.findtext('temperature'))-273.15,'P_bar_abs':float(p.findtext('pressure'))/1e5,'m_kg_s':float(p.findtext('massflow')),'h_kJ_kg':float(p.findtext('enthalpy')),'s_kJ_kgK':float(p.findtext('entropy')),'x_vapeur_molaire':float(vapor.findtext('molarfraction') or 0),'NH3_z_molaire':float(phase.findtext('Compounds/Compound[Name="Ammonia"]/MoleFraction')),'rho_kg_m3':float(p.findtext('density'))}
    f=lambda tag,key:float(obj[tag].findtext(key))
    wt=f('E1','EnergyFlow'); wp=f('E4','EnergyFlow'); qin=f('HX-2','Q'); qout=f('HX-3','Q')
    s=streams; gaps={'HX-2 chaud entrée / NH₃ sortie':s['SURFACE WATER IN']['T_C']-s['1A']['T_C'],'HX-2 chaud sortie / NH₃ entrée':s['SURFACE WATER OUT']['T_C']-s['4']['T_C'],'HX-3 NH₃ entrée / froid sortie':s['2']['T_C']-s['DEPTH WATER OUT']['T_C'],'HX-3 NH₃ sortie / froid entrée':s['3']['T_C']-s['DEPTH WATER IN']['T_C']}
    metrics=dict(wt_kW=wt,wp_kW=wp,net_kW=wt-wp,eta_pct=100*(wt-wp)/qin,qin_kW=qin,qout_kW=qout,hot_out_C=s['SURFACE WATER OUT']['T_C'],cold_out_C=s['DEPTH WATER OUT']['T_C'],min_gap_K=min(gaps.values()),residual_kW=qin-qout-wt+wp)
    equipment={tag:{key:obj[tag].findtext(key) for key in keys} for tag,keys in {'X-1':['CalcMode','ProcessPath','AdiabaticEfficiency','POut','DeltaQ','Speed'],'PUMP-1':['CalcMode','Eficiencia','Pout','DeltaQ','NPSH','Head'],'HX-2':['CalculationMode','OutletVaporFraction1','FlowDir','Q','OverallCoefficient','Area','MITA','LMTD','HeatLoss','HotSidePressureDrop','ColdSidePressureDrop'],'HX-3':['CalculationMode','OutletVaporFraction1','FlowDir','Q','OverallCoefficient','Area','MITA','LMTD','HeatLoss','HotSidePressureDrop','ColdSidePressureDrop'],'R-1':['Converged','IterationsTaken','MaximumIterations']}.items()}
    ref={'version':r.findtext('GeneralInfo/BuildVersion'),'property_package':r.find('PropertyPackages')[0].findtext('ComponentName'),'streams':streams,'metrics':metrics,'equipment':equipment,'gaps_K':gaps}
    (BASE/'reference.json').write_text(json.dumps(ref,ensure_ascii=False,indent=2),encoding='utf-8')
    with (BASE/'courants_dwsim.csv').open('w',encoding='utf-8-sig',newline='') as file:
        w=csv.DictWriter(file,fieldnames=['courant',*next(iter(streams.values()))]);w.writeheader();w.writerows({'courant':k,**v} for k,v in streams.items())
    with (BASE/'resultats_dwsim.csv').open('w',encoding='utf-8-sig',newline='') as file:
        w=csv.writer(file);w.writerow(['indicateur','valeur']);w.writerows(metrics.items())
    return ref
if __name__=='__main__': print(extract()['metrics'])
