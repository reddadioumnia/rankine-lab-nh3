"""Graphiques Plotly, indépendants de Streamlit."""
import plotly.graph_objects as go
from cycle_rankine import dome

COLORS={'nh3':'#14b8a6','hot':'#f59e0b','cold':'#38bdf8','muted':'#94a3b8','bad':'#ef4444'}
def flowsheet(r):
    fig=go.Figure(); nodes={'HX-2':(2,3,'Évaporateur'),'X-1':(5,3,'Turbine'),'HX-3':(5,0,'Condenseur'),'PUMP-1':(2,0,'Pompe'),'R-1':(3.5,3,'Recyclage')}
    def arrow(x,y,x2,y2,color):
        fig.add_annotation(x=x2,y=y2,ax=x,ay=y,axref='x',ayref='y',xref='x',yref='y',showarrow=True,arrowhead=2,arrowwidth=2,arrowcolor=color)
    for a,b in [((2.55,3),(3.15,3)),((3.85,3),(4.45,3)),((5,2.65),(5,.35)),((4.45,0),(2.55,0)),((2,.35),(2,2.65))]: arrow(*a,*b,COLORS['nh3'])
    for name,(x,y,desc) in nodes.items():
        w=.32 if name=='R-1' else .54
        fig.add_shape(type='rect',x0=x-w,x1=x+w,y0=y-.34,y1=y+.34,line=dict(color=COLORS['nh3']),fillcolor='rgba(20,184,166,.12)')
        fig.add_annotation(x=x,y=y,text=f'<b>{name}</b><br>{desc}',showarrow=False,font=dict(size=12))
    for k,x,y in [('1A',2.85,3.24),('1',4.15,3.24),('2',5.26,1.5),('3',3.5,.23),('4',1.78,1.5)]:
        st=r['states'][k]; fig.add_annotation(x=x,y=y,text=f'{k} · {st["T_C"]:.2f} °C',showarrow=False,font=dict(size=10,color=COLORS['nh3']))
    arrow(.25,3,1.45,3,COLORS['hot']); arrow(2,3.35,2,4.05,COLORS['hot']); arrow(6.8,0,5.55,0,COLORS['cold']); arrow(5,-.35,5,-1.05,COLORS['cold'])
    for x,y,text,col in [(0.65,3.35,f'Surface entrée<br>{r["inputs"]["t_hot"]:.2f} °C',COLORS['hot']),(2.55,4.05,f'Surface sortie {r["hot_out_C"]:.2f} °C',COLORS['hot']),(6.25,.35,f'Profondeur entrée<br>{r["inputs"]["t_cold"]:.2f} °C',COLORS['cold']),(5,-1.28,f'Profondeur sortie {r["cold_out_C"]:.2f} °C',COLORS['cold'])]: fig.add_annotation(x=x,y=y,text=text,showarrow=False,font=dict(size=11,color=col))
    fig.update_layout(height=420,margin=dict(l=12,r=12,t=10,b=10),xaxis=dict(range=[-.1,7.2],visible=False,fixedrange=True),yaxis=dict(range=[-1.55,4.5],visible=False,fixedrange=True),showlegend=False)
    return fig

def ts_diagram(r):
    d=dome(); fig=go.Figure()
    for j,label in [(1,'Liquide saturé PR'),(2,'Vapeur saturée PR')]:
        fig.add_scatter(x=[v[j] for v in d],y=[v[0] for v in d],mode='lines',name=label,line=dict(color=COLORS['muted'],width=1.5))
    order=['1','2','3','4','1A','1']; st=r['states']
    fig.add_scatter(x=[st[k]['s_kJ_kgK'] for k in order],y=[st[k]['T_C'] for k in order],mode='lines+markers+text',text=['1 / 1A','2','3','4','',''],textposition=['top right','bottom right','bottom left','top left','top right','top right'],name='États PR ; segments interpolés',line=dict(color=COLORS['nh3'],width=3,dash='dash'),marker=dict(size=8),hovertemplate='s=%{x:.5f} kJ/(kg·K)<br>T=%{y:.3f} °C<extra></extra>')
    fig.update_layout(height=470,xaxis_title='Entropie massique (kJ/kg/K) — référence gaz idéal 298,15 K, 1 atm',yaxis_title='Température (°C)',legend=dict(orientation='h',y=-.25),margin=dict(t=20,b=100,l=50,r=25))
    return fig

def sensitivity_plot(rows,metric,xlabel,ylabel):
    fig=go.Figure(); fig.add_scatter(x=[r['valeur'] for r in rows],y=[r.get(metric) for r in rows],mode='lines',name='Calcul théorique',line=dict(color=COLORS['muted']),connectgaps=False)
    for status,col in [('OK',COLORS['nh3']),('Irréalisable',COLORS['bad']),('Hors validité / pompe',COLORS['hot'])]:
        rr=[r for r in rows if r['statut']==status]; fig.add_scatter(x=[r['valeur'] for r in rr],y=[r.get(metric) for r in rr],mode='markers',name=status,marker=dict(size=9,color=col),text=[r.get('diagnostic','') for r in rr],hovertemplate='%{x:.4g}<br>%{y:.5g}<br>%{text}<extra></extra>')
    if metric=='min_gap_K': fig.add_hline(y=0,line_dash='dash',line_color=COLORS['bad'])
    fig.update_layout(xaxis_title=xlabel,yaxis_title=ylabel,height=420,legend=dict(orientation='h',y=-.23),margin=dict(t=20,b=90)); return fig
