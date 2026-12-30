"""Verifiche dei nuovi schemi, selezione e percorso EC8-3:2005."""
import math,json
from calc_engine import calculate
from campi import DEFAULT_INPUTS

def run():
 from verifica_mcft import run as check_mcft
 check_mcft()
 from verifica_convergenza import run as check_convergence
 check_convergence()
 from verifica_equilibrio import run as check_equilibrium
 check_equilibrium()
 from verifica_programma import main
 main()
 b=calculate(dict(DEFAULT_INPUTS,costruzione='Esistente',VR_ec2_2004=200))
 p=b['inputs'];e=b['ec8'];fc=38/1.5;fy=450/1.15;ac=math.pi*400**2/4
 vn=400/6000*100000/1000
 vc=.16*max(.5,100*.01568)*(1-.16*5)*math.sqrt(fc)*ac/1000
 vw=math.pi/2*(math.pi*10**2/4)/200*fy*420/1000
 assert math.isclose(e['VR_cyclic'],(vn+vc+vw)/1.15)
 assert math.isclose(e['capacity'],min(200,(vn+vc+vw)/1.15))
 r=calculate(dict(DEFAULT_INPUTS,mu=4,VR_ec2_2004=200))
 assert r['ec8']['degradation']==.85 and math.isclose(r['values']['s2_B25'],.85)  # TCI-D1: C8.7.2.8 con min(5; μΔ,pl)
 short=calculate(dict(DEFAULT_INPUTS,Ls=800,metodo_z='Manuale',zman=300,VR_ec2_2004=200))['ec8']
 delta=math.atan(500/1600)
 expected=4/7/1.15*(1+1.35*100000/(ac*fc))*(1+.45*100*.01568)*math.sqrt(fc)*400*300*math.sin(2*delta)/1000
 assert math.isclose(short['VR_diagonal'],expected)
 assert math.isnan(calculate()['ec8']['capacity'])
 from gui_app import TaglioCircolareApp,abilita_alta_risoluzione
 abilita_alta_risoluzione();a=TaglioCircolareApp();a.update()
 try:
  assert a.notebook.tab(a.trees['Taglio Esistente'].master,'state')=='disabled'
  a.vars['costruzione'].set('Esistente');a.recalculate();a.update()
  assert a.notebook.tab(a.trees['Taglio Nuovo'].master,'state')=='disabled' and str(a.entries['LC'].cget('state'))=='readonly'
  a.vars['tipo'].set('Spirale');a.vars['Ls'].set('3075');a.recalculate();a.notebook.select(a.canvases[0][0].master);a.update();a.redraw();a.update();c=a.canvases[0][0]
  assert not c.find_withtag('staffa_circolare') and c.find_withtag('spirale')
  boundary=c.coords(c.find_withtag('tratto_longitudinale')[0]);coords=c.coords(c.find_withtag('spirale')[0])
  assert min(coords[::2])>=boundary[0]-1e-8 and max(coords[::2])<=boundary[2]+1e-8
  assert all(boundary[1]<=y<=boundary[3] for y in coords[1::2])
  tree=a.trees['Taglio Esistente'];tree.selection_set('ec8_VR_cyclic');a.selection(type('E',(),{'widget':tree})())
  assert a.detail.get().startswith('VR,A12 — Resistenza ciclica') and 'A.12:' in a.detail.get()
  before=a.result
  if a.monitor_adapter.job:a.after_cancel(a.monitor_adapter.job)
  a.monitor_adapter.provider=None
  for dpi,work in [(96,(0,0,1920,1040)),(192,(0,0,3840,2160)),(144,(-1366,0,0,728))]:
   a.monitor_adapter.apply(dpi,work);a.update();assert a.result is before
   for i in range(5):
    a.input_notebook.select(i);a.update()
    visible=[w.winfo_width() for k,w in a.entries.items() if w.winfo_ismapped() and k!='costruzione']
    assert max(visible)-min(visible)<=2
  return {'sezione_inscritta_e_corde':True,'equilibrio_NM':True,'raffinamento_NM_e_sezione':True,'arresti_numerici_controllati':True,'SMCFT_iterativa':True,'SMCFT_esempi_pubblicati_4_23_e_3_03_MPa':True,'SMCFT_fx_indipendente':True,'regressione_altri_percorsi':True,'EC8_A12_A14_A16':True,'EC8_confronto_EC2_richiesto':True,'spirale_contenuta_senza_staffe':True,'nuovo_esistente':True,'nomi_estesi_e_note':True,'monitor_simulati':3}
 finally:a.destroy()
if __name__=='__main__':print(json.dumps(run(),ensure_ascii=False,indent=2))

