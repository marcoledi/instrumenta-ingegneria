"""Regressioni su formattazione, armature ordinarie e larghezze GUI."""
import math
from campi import fmt
from calc_engine import calculate
from geometria_armature import reinforcement_geometry

def run(gui=True):
 for value,expected in [(2,'2,00'),(1.234,'1,23'),(-4.567,'-4,57'),(10000,'10000,00'),(-0.001,'0,00')]:assert fmt(value)==expected
 base=calculate();changed=calculate({'passo_staffe_ordinarie':400});hidden=calculate({'staffe_ordinarie':'NO'})
 for other in (changed,hidden):
  for k,v in base['values'].items():
   assert v==other['values'][k] or isinstance(v,float) and math.isnan(v) and math.isnan(other['values'][k]),k
 assert base['status']==changed['status']==hidden['status']
 bg=reinforcement_geometry(base);cg=reinforcement_geometry(changed)
 assert len(bg['ordinary'])>len(cg['ordinary'])>0
 assert not reinforcement_geometry(hidden)['ordinary']
 xs={q[0] for q in base['geometry']['anchors']}
 assert all(q['path'][0][0] in xs for q in bg['loops'])
 result={'formato_due_decimali':True,'staffe_ordinarie_escluse_calcolo':True,'staffe_locali_assi_ancoranti':True}
 if gui:
  from gui_app import AncoraggiApp
  a=AncoraggiApp();a.update()
  try:
   widths=[]
   for tab in a.input_notebook.tabs():
    a.input_notebook.select(tab);a.update()
    widths.extend(e.winfo_width() for e in a.entries.values() if e.winfo_ismapped())
   assert max(widths)-min(widths)<=2,sorted(set(widths))
   result['input_uniformi_px']=sorted(set(widths))
  finally:a.destroy()
 return result
if __name__=='__main__':print(run())

