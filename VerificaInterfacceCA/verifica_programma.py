"""Controlli numerici, coerenza spinotti, importazione e scala delle finestre."""
import json,math,tempfile,zipfile,time
from pathlib import Path
from calc_engine_interfaccia import *

def run():
 from gui_app_interfaccia import Launcher,enable_dpi,resource_path
 cases=json.loads(Path(resource_path('regressione.json')).read_text(encoding='utf-8'))
 for case in cases:
  r=calculate(case['inputs'],case['mode'])
  for k,v in case['expected'].items():
   if isinstance(v,(int,float)) and not isinstance(v,bool):assert math.isclose(r[k],v,rel_tol=1e-11,abs_tol=1e-11),(case,k)
   else:assert r[k]==v,k
 for change in ({'nx':0},{'ny':2.5},{'sx':0},{'sx':2000},{'ny':5}):
  try:calculate({**DEFAULT_SURFACE,**change},'surface')
  except InputError:pass
  else:raise AssertionError(change)
 r=calculate({**DEFAULT_SURFACE,'nx':3,'ny':2,'sx':300},'surface')
 assert math.isclose(r['Asi'],6*math.pi*16**2/4)
 enable_dpi();a=Launcher();a.update();report={'regressioni_numeriche':len(cases),'griglie_non_valide':5}
 try:
  for mode in ('surface','beam'):
   a.open_mode(mode);w=a.windows[mode];w.update()
   if w.monitor_adapter.job:w.after_cancel(w.monitor_adapter.job)
   w.monitor_adapter.provider=None
   assert w.res is not None
   if mode=='surface':
    assert len(w.plan.find_withtag('spinotto_pianta'))==6
    assert len(w.sec.find_withtag('spinotto_sezione'))==2
    w.vars['nx'].set('3');w.vars['sx'].set('300');w.recalc(False);w.update()
    assert len(w.plan.find_withtag('spinotto_pianta'))==9 and len(w.sec.find_withtag('spinotto_sezione'))==3
    assert w.vars['n'].get()=='9'
    assert math.isclose(w.res['Asi'],9*math.pi*16**2/4)
   else:
    assert w.sec.find_withtag('trave_cap') and len(w.sec.find_withtag('braccio_staffa'))==6
    from schemi import beam_positions
    for n,step in ((3,1000),(3,300),(6,200)):
     w.vars['n'].set(str(n));w.vars['s'].set(str(step));w.recalc(False);w.update()
     xs,ys,count=beam_positions(w.values())
     assert len(w.plan.find_withtag('braccio_pianta'))==n*count
     assert len(w.sec.find_withtag('braccio_staffa'))==n
     captions=[w.plan.itemcget(i,'text') for i in w.plan.find_all() if w.plan.type(i)=='text']
     assert 'L = 1000 mm' in captions
    report['bracci_coerenti_su_1000_mm']=True
   assert not any('Spessore schematico' in w.sec.itemcget(i,'text') for i in w.sec.find_all() if w.sec.type(i)=='text')
   before=w.res
   for dpi,work in [(96,(0,0,1920,1040)),(192,(0,0,3840,2160)),(144,(-1366,0,0,728))]:
    w.monitor_adapter.apply(dpi,work);w.update();assert w.res is before
    widths=[e.winfo_width() for e in w.entries.values()]
    assert max(widths)-min(widths)<=2,(mode,widths)
   w.vars['VEd'].set('');w.recalc(False);assert w.res is None and not w.plan.find_all()
   w.load_defaults();w.update()
   from relazione_interfaccia import export_report
   with tempfile.TemporaryDirectory() as tmp:
    path=Path(tmp)/'relazione.docx';export_report(path,w.values(),mode,w.res)
    with zipfile.ZipFile(path) as z:
     xml=z.read('word/document.xml').decode()
     assert 'Excel' not in xml and 'Responsabilità del progettista' in xml
   w.withdraw()
  report.update(coerenza_pianta_sezione=True,ricalcolo=True,monitor_simulati=3,input_uniformi=True,relazione_Word=True)
 finally:a.destroy()
 return report
if __name__=='__main__':print(json.dumps(run(),ensure_ascii=False,indent=2))
