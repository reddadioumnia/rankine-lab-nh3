import json
from pathlib import Path
from dataclasses import replace
import pytest
from cycle_rankine import Inputs, SCENARIOS, simuler, sat, dome, FIELDS
from analysis_tools import sweep
from visuals import flowsheet, ts_diagram, sensitivity_plot
from extract_reference import extract

BASE=Path(__file__).resolve().parents[1]

def test_reference():
    r=simuler(); ref=json.loads((BASE/'source/reference.json').read_text(encoding='utf-8'))['metrics']
    assert r['net_kW']==pytest.approx(31.69,abs=.03)
    assert r['eta_pct']==pytest.approx(2.485,abs=.005)
    assert r['feasible'] and r['pump_entropy_ok']
    for k in ['wt_kW','wp_kW','net_kW','qin_kW','qout_kW']: assert r[k]==pytest.approx(ref[k],rel=.002)
    assert abs(r['residual_kW'])<1e-8
    assert r['states']['1']==r['states']['1A']
    assert r['states']['2']['x_vapeur']==pytest.approx(.984684,abs=.001)
    assert r['states']['3']['x_vapeur']==0
    assert r['states']['4']['x_vapeur'] is None

def test_pure_water():
    r=simuler(scenario=SCENARIOS[1]); assert not r['feasible']
    assert r['min_gap_K']==pytest.approx(-3.35,abs=.1)
    assert r['gaps_K']['HX-3 NH₃ entrée / froid sortie']<0
    assert r['net_kW']==pytest.approx(simuler()['net_kW'])

def test_flow_change():
    a=simuler(); b=simuler(m_nh3=.5)
    assert b['net_kW']==pytest.approx(.5*a['net_kW'])
    assert b['cold_out_C']<a['cold_out_C'] and b['hot_out_C']>a['hot_out_C']
    assert b['eta_pct']==pytest.approx(a['eta_pct'])

@pytest.mark.parametrize('kw',[{'m_nh3':0},{'p_high':5,'p_low':6},{'eta_t':0},{'t_hot':10,'t_cold':15},{'m_cold':float('nan')}])
def test_invalid(kw):
    with pytest.raises(ValueError): simuler(**kw)

@pytest.mark.parametrize('key,val,output',[('p_high',9.,'net_kW'),('p_low',6.5,'net_kW'),('eta_t',80.,'net_kW'),('eta_p',80.,'wp_kW'),('t_hot',26.,'hot_out_C'),('m_hot',200.,'hot_out_C'),('t_cold',6.,'cold_out_C'),('m_cold',50.,'cold_out_C')])
def test_each_control(key,val,output):
    assert simuler(**{key:val})[output]!=pytest.approx(simuler()[output],abs=1e-7)

def test_sweep_and_figures():
    r=simuler(); rows=sweep(Inputs(scenario=SCENARIOS[1]),'m_nh3',.3,1.5,7)
    assert any(x['statut']=='Irréalisable' for x in rows) and any(x['statut']=='OK' for x in rows)
    assert len(dome())>=80
    for fig in [flowsheet(r),ts_diagram(r),sensitivity_plot(rows,'net_kW','débit','kW')]: assert len(fig.to_json())>100

def test_extraction():
    ref=extract(); assert ref['version']=='8.6.6.0'; assert ref['streams']['DEPTH WATER IN']['NH3_z_molaire']==.5
    assert ref['equipment']['PUMP-1']['Eficiencia']=='75'

def test_pump_warning_and_mixture_extrapolation():
    r=simuler(eta_p=100,t_cold=8)
    assert not r['pump_entropy_ok']; assert any('Mélange profond' in s for s in r['warnings'])
