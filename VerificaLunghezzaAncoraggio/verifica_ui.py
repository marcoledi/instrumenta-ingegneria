"""Controlli dell'interfaccia, dei campi piega e dell'adattamento monitor."""
import math
from gui_app import App,enable_dpi
from campi import DEFAULTS
from calc_engine import calculate,MODES

def run():
 # Lunghezza totale: influenza il margine/esito del metodo generale in trazione.
 general='Ancoraggio con piega o uncino in trazione'
 r=calculate(dict(DEFAULTS,bend_mode=general,total_available=200))['results'][MODES[2]]
 q=calculate(dict(DEFAULTS,bend_mode=general,total_available=800))['results'][MODES[2]]
 assert r['required']==q['required'] and not r['ok'] and q['ok']
 a=calculate(dict(DEFAULTS,total_available=1))['results'][MODES[2]]
 b=calculate(dict(DEFAULTS,total_available=999))['results'][MODES[2]]
 assert a['margin']==b['margin'] and a['available']==DEFAULTS['available']
 enable_dpi();app=App();app.update()
 try:
  if app.monitor_adapter.job:app.after_cancel(app.monitor_adapter.job)
  app.monitor_adapter.provider=None
  assert app.widgets['total_available'].cget('state')=='disabled'
  app.vars['bend_mode'].set('Generale in trazione');app.recalc(False);app.update()
  assert app.widgets['total_available'].cget('state')=='normal'
  app.vars['total_available'].set('800');app.recalc(False);assert app.result['results'][MODES[2]]['available']==800
  before=app.result;checks=0
  for dpi,area in [(96,(0,0,1920,1040)),(192,(0,0,3840,2160)),(144,(-1366,0,0,728))]:
   app.monitor_adapter.apply(dpi,area);app.update();assert app.result is before
   for i in range(6):
    app.inputs.select(i);app.update()
    widths=[w.winfo_width() for w in app.widgets.values() if w.winfo_ismapped()]
    assert max(widths)-min(widths)<=2,(i,widths)
    inner=app.input_inners[i]
    for label in inner.grid_slaves(column=0):
     if int(label.grid_info().get('columnspan',1))==1:
      assert label.winfo_reqwidth()<=label.winfo_width()+1
    checks+=len(widths)
  for mode in MODES:assert int(app.outcomes[mode].grid_info()['row'])>0
 finally:app.destroy()
 return {'regressione_numerica':True,'lbd_tot_solo_generale_trazione':True,'monitor_simulati':3,'controlli_larghezza_input':checks,'esito_sotto_tabella':True}
if __name__=='__main__':print(run())
