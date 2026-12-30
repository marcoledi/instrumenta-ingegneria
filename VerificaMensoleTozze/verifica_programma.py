"""Controlli numerici (esempio di riferimento e casi limite), interfaccia, monitor e relazione Word."""
import json,math,tempfile,zipfile
from pathlib import Path
from calc_engine import calculate,DEFAULT_INPUTS,InputError,TIPI_STAFFE,COEFFICIENTI

def numerici(cases):
 for case in cases:
  r=calculate(case['inputs'])
  for k,(atteso,tol) in case['atteso'].items():
   assert abs(r[k]-atteso)<=tol,(case['nome'],k,r[k],atteso)
  for k,v in case['flag'].items():assert r[k]==v,(case['nome'],k)
 # Casi indipendenti calcolati a mano
 r=calculate({**DEFAULT_INPUTS,'HEd':0})
 assert r['e']==0 and math.isclose(r['Ft'],r['Fc4']) and math.isclose(r['FEd'],700)
 assert math.isclose(r['Fc'],math.hypot(r['Fc4'],700),rel_tol=1e-12)   # equilibrio del nodo 1
 r=calculate({**DEFAULT_INPUTS,'coeff':COEFFICIENTI[1]})
 assert math.isclose(r['nu1'],1-37.35/250) and math.isclose(r['nu'],0.6*(1-37.35/250))
 # MEN-D1/D2: opzione NTC con ν′ = min(0,83; 1 − fck/250) e ν della (6.6N) nella (6.5)
 r=calculate(DEFAULT_INPUTS); assert r['nu1']==0.83 and math.isclose(r['nu'],0.6*(1-37.35/250))
 assert math.isclose(r['VRd_max'],0.5*400*350*0.6*(1-37.35/250)*0.85*37.35/1.5/1000)
 r=calculate({**DEFAULT_INPUTS,'fck':60}); assert math.isclose(r['nu1'],0.76) and math.isclose(r['sigma_rd2'],0.76*0.85*60/1.5)
 # tanθ oltre 2,5: limite EC2 J.3(1)
 r=calculate({**DEFAULT_INPUTS,'ac':20,'lc':30,'VEd':100,'HEd':0})
 assert r['tan_theta']>2.5 and r['tan_eff']==2.5 and any('2,5' in a for a in r['avvisi'])
 # carico lontano: mensola non tozza
 r=calculate({**DEFAULT_INPUTS,'ac':400,'L':600})
 assert not r['tozza'] and not r['ok']
 # staffe verticali con ac > 0,5 hc e HEd di compressione: VRd,c > 0
 r=calculate({**DEFAULT_INPUTS,'ac':230,'L':350,'HEd':-50,'tipo_staffe':TIPI_STAFFE[0]})
 assert not r['orizzontali'] and r['VRdc']>0 and r['sigma_cp']>0
 # valori calcolati a mano, separatamente dal motore (fcd = 21,165; ν′ = 0,83; e = −5 mm; z = 280 mm)
 assert abs(r['tan_theta']-1.018888)<1e-5,r['tan_theta']
 assert abs(r['Fwd']-224.682)<1e-2,r['Fwd']            # EC2 J.3(3): VEd(2/tanθ − 1)/3
 assert abs(r['VRdc']-101.683)<1e-2,r['VRdc']          # NTC [4.1.23] con σcp = 0,3125 MPa
 assert abs(r['Asw_min']-894.444)<1e-2,r['Asw_min']    # 0,5·VEd/fyd con VEd > VRd,c
 # gerarchia delle resistenze NTC §4.1.2.3.7: rispettata nell'esempio, violata con 8ϕ20
 r=calculate(DEFAULT_INPUTS); assert r['ok'] and r['eta_gerarchia']<1 and abs(r['eta_max']-0.9396)<5e-4
 r=calculate({**DEFAULT_INPUTS,'n_t':8}); assert not r['ok'] and r['eta_gerarchia']>1.6
 # tirante compresso con HEd di compressione forte: modello non applicabile
 r=calculate({**DEFAULT_INPUTS,'HEd':-400}); assert r['Ft']<0 and not r['ok'] and any('Ft ≤ 0' in a for a in r['avvisi'])
 assert all('.' not in a.split('(')[0] for a in r['avvisi'])   # virgola decimale negli avvisi
 # piastra più larga della mensola: nodo 1 con larghezza b
 r=calculate({**DEFAULT_INPUTS,'bc':600}); assert r['b_n1']==400
 # con HEd di trazione VRd,c è nullo (NTC §4.1.2.3.5.1)
 assert calculate({**DEFAULT_INPUTS,'tipo_staffe':TIPI_STAFFE[2]})['VRdc']==0
 # forma rettangolare: hb ignorata e posta pari a hc
 assert calculate({**DEFAULT_INPUTS,'forma':'Rettangolare','hb':50})['h_bordo']==400
 non_validi=0
 for change in ({'b':0},{'hb':500},{'forma':'Con smusso','L1':300},{'d1':400},{'n_t':2.5},{'VEd':0},{'forma':'Ovale'},{'fck':250,'coeff':COEFFICIENTI[1]},{'fck':95}):
  try:calculate({**DEFAULT_INPUTS,**change})
  except InputError:non_validi+=1
  else:raise AssertionError(change)
 return non_validi

def run():
 from gui_app import MensoleApp,enable_dpi,resource_path
 cases=json.loads(Path(resource_path('regressione.json')).read_text(encoding='utf-8'))['casi']
 report={'regressioni_esempio':len(cases),'input_non_validi':numerici(cases)}
 enable_dpi();w=MensoleApp();w.update()
 try:
  if w.monitor_adapter.job:w.after_cancel(w.monitor_adapter.job)
  w.monitor_adapter.provider=None
  assert w.res is not None and w.res['ok']
  for forma in ('Rettangolare','Rastremata','Con smusso'):
   w.vars['forma'].set(forma);w.recalc(False);w.update()
   assert w.elev.find_withtag('mensola') and w.elev.find_withtag('tirante') and w.elev.find_withtag('puntone')
   assert (str(w.entries['hb'].cget('state'))=='disabled')==(forma=='Rettangolare')
   assert (str(w.entries['L1'].cget('state'))=='normal')==(forma=='Con smusso')
  assert len(w.sec.find_withtag('barra'))==4 and len(w.elev.find_withtag('staffa'))==4
  w.vars['n_t'].set('5');w.recalc(False);w.update();assert len(w.sec.find_withtag('barra'))==5
  before=w.res
  for dpi,work in [(96,(0,0,1920,1040)),(192,(0,0,3840,2160)),(144,(-1366,0,0,728))]:
   w.monitor_adapter.apply(dpi,work);w.update();assert w.res is before
   widths=[e.winfo_width() for e in w.entries.values()]
   assert max(widths)-min(widths)<=2,widths
  w.vars['VEd'].set('');w.recalc(False);assert w.res is None and not w.elev.find_all()
  w.load_defaults();w.update()
  from relazione import export_report
  with tempfile.TemporaryDirectory() as tmp:
   path=Path(tmp)/'relazione.docx';export_report(path,w.res)
   with zipfile.ZipFile(path) as z:
    xml=z.read('word/document.xml').decode()
    assert 'Responsabilità del progettista' in xml and 'J.3' in xml
  report.update(forme_disegnate=3,monitor_simulati=3,input_uniformi=True,relazione_Word=True)
 finally:w.destroy()
 return report
if __name__=='__main__':print(json.dumps(run(),ensure_ascii=False,indent=2))
