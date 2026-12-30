"""Verifiche dello strato esistente, armature, descrizioni e scala monitor."""
import math,json
from pathlib import Path
from calc_engine import calculate,InputError
from campi import DEFAULT_INPUTS,META
from geometria_armature import reinforcement_geometry
from descrizioni import full_label,detail_text

def run(gui=True):
 base=calculate();assert base['inputs']['s5_k10']==0.5
 old=calculate({'s5_k10':1});assert old['inputs']['s5_k10']==0.5
 # Coefficiente delle staffe chiuse, valutazione indipendente della resistenza.
 # R013-1: la resistenza delle staffe si calcola solo con armatura a taglio attiva (SI).
 shear=calculate({'armatura_V':'SI'});p=shear['inputs'];g=shear['get']
 expected=.5*p['s3_nre_V']*math.pi*p['s3_re_V']**2/4*p['fyk_re']/g('s0_B46')/1000
 assert math.isclose(g('s5_B10'),expected)
 support=calculate({'cordolo_esistente':'SI','h_esistente':200,'fck_esistente':20,'aderenza_esistente':12})
 assert support['get']('s0_B27')==600 and support['inputs']['h']==400
 assert support['get']('s0_B9')==20 and support['get']('s4_B43')==20
 assert support['get']('s1_B32')==12 and support['get']('s3_B10')==12 and support['get']('s4_B61')==12
 assert math.isclose(support['get']('s1_B23')/base['get']('s1_B23'),math.sqrt(20/30))
 assert math.isclose(support['get']('s1_B45'),12*math.pi*24*260/1000)
 assert support['status']!='INPUT MANCANTI / NON AMMISSIBILI'
 stronger=calculate({'cordolo_esistente':'SI','fck_esistente':40,'aderenza_esistente':25})
 assert stronger['support']['fck']==30 and stronger['support']['bond']==15
 cross=calculate({'cordolo_esistente':'SI','h':200,'h_esistente':200,'hef':260})
 assert cross['get']('s0_B27')==400 and cross['inputs']['hef']>cross['inputs']['h']
 for edits in ({'cordolo_esistente':'SI','h_esistente':0},{'cordolo_esistente':'SI','fck_esistente':0},{'cordolo_esistente':'SI','aderenza_esistente':0},{'cordolo_esistente':'SI','s3_l1_N':601}):
  try:calculate(edits)
  except InputError:pass
  else:raise AssertionError(edits)
 geom=reinforcement_geometry(base);assert len(geom['u_bars'])==3 and len(geom['loops'])==2
 assert sum(u['effective'] for u in geom['u_bars'])==6
 assert sum(u['effective'] for u in geom['loops'])==4
 assert max(pt[2] for u in geom['u_bars'] for pt in u['path'])==140
 deep=reinforcement_geometry(calculate({'cordolo_esistente':'SI','s3_l1_N':500}))
 assert max(pt[2] for u in deep['u_bars'] for pt in u['path'])==500
 for key,m in META.items():
  label=full_label(key,META);assert detail_text(key,META).startswith(label)
  if key.startswith(('s1','s2','s4','s5')) and len(m['label'])<14 and m['label'] not in ('esito','esito finale','attiva / presente'):assert ' - ' in label,(key,label)
 report={'strato_esistente':True,'minimo_materiali':True,'ancoranti_oltre_nuovo':True,'lunghezze_dal_bordo_superiore':True,'staffe_k10':0.5,'nomi_e_note':len(META)}
 if gui:
  from gui_app import AncoraggiApp,abilita_alta_risoluzione
  from tkinter import font
  abilita_alta_risoluzione();a=AncoraggiApp();a.update()
  try:
   assert a.main.sashpos(0)>420
   assert a.scrolls[0].scroll.winfo_ismapped()
   assert [a.notebook.tab(t,'text') for t in a.notebook.tabs()]==['Schema ancoraggi','Derivate','Trazione','Taglio','Schema armatura','Arm. Trazione','Arm. Taglio','Interazione']
   tree=a.trees['Verifiche Trazione'];tree.selection_set('s1_B7');a.selection(type('E',(),{'widget':tree})());assert a.detail.get().startswith('NRd,s - Resistenza di progetto')
   a.notebook.select(4);a.update();cv=a.canvases[1][0]
   assert len(cv.find_withtag('braccio_N'))==6
   for tag in ('U1','U2','U3'):assert len(cv.find_withtag(tag))==5
   for tag in ('S1','S2'):assert len(cv.find_withtag(tag))==3
   adapter=a.monitor_adapter;adapter.stop();adapter.provider=None;before=a.result
   checks=0
   for dpi,work in [(192,(0,0,3840,2160)),(96,(0,0,1920,1040)),(144,(-1366,0,0,728)),(192,(0,0,3840,2160))]:
    adapter.apply(dpi,work);a.update();assert a.result is before
    for key,e in a.entries.items():
     if e.winfo_class()!='Entry':continue
     f=font.Font(font=e.cget('font'))
     if f.measure(a.vars[key].get())+4>e.winfo_width():
      original=e.get();e.icursor('end');e.xview('end');a.update();assert e.get()==original and e.xview()[1]==1,key
     assert f.metrics('linespace')+2<=e.winfo_height(),key
     checks+=1
   a.vars['cordolo_esistente'].set('SI');assert a.recalculate();a.update();assert a.result['support']['h_total']==600
   assert len(cv.find_withtag('cordolo_esistente'))==2
   # Salvataggio dei nuovi dati nel progetto e compatibilità dei file precedenti.
   old_inputs={k:v for k,v in DEFAULT_INPUTS.items() if k not in ('cordolo_esistente','h_esistente','fck_esistente','aderenza_esistente')}
   a.load_values(old_inputs);assert a.result['inputs']['cordolo_esistente']=='NO'
   assert all(a.entries[k].cget('state')=='disabled' for k in ('h_esistente','fck_esistente','aderenza_esistente'))
   report['controlli_testo_DPI']=checks;report['GUI']=True
  finally:a.destroy()
 return report
if __name__=='__main__':print(json.dumps(run(),indent=2,ensure_ascii=False))

