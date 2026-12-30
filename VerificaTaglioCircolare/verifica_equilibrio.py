import math
from campi import DEFAULT_INPUTS
from equilibrio import solve
from calc_engine import calculate,InputError

def run():
 p=dict(DEFAULT_INPUTS,metodo_z='Equilibrio N-M')
 e=solve(p);fine=solve(p,960)
 assert abs(e['residual_N'])<1e-4 and abs(e['residual_M'])<1e-4
 for k in ('x','z'):assert abs(e[k]-fine[k])/fine[k]<.001
 # Independent reconstruction of the moment using the two internal resultants.
 assert abs((e['C']*e['y_compression']-e['T']*e['y_tension'])/1000-p['MEd'])<1e-4
 assert abs(e['C']-e['T']-p['NEd'])<1e-4
 neg=solve(dict(p,MEd=-100))
 assert math.isclose(e['z'],neg['z']) and neg['compression_side']=='Inferiore'
 assert math.isclose(e['M_internal'],-neg['M_internal'])
 for invalid in [dict(MEd=0),dict(MEd=1000),dict(fck=60),dict(eps_cu=.0001)]:
  try:calculate(dict(p,**invalid))
  except InputError:pass
  else:raise AssertionError(invalid)
 result=calculate(p)
 assert result['values']['s0_B38']==result['equilibrium']['z']
 assert result['inputs']['x']==result['equilibrium']['x']
 assert result['inscribed']['status']=='VERIFICA SODDISFATTA'
 assert next(x for x in result['summary'] if x['name']=='Nuovo — EC2')['status']=='VERIFICA SODDISFATTA'
 from verifica_inscritta import run as check_fit
 check_fit()
 from gui_app import TaglioCircolareApp
 a=TaglioCircolareApp()
 try:
  a.vars['metodo_z'].set('Equilibrio N-M');a.recalculate();a.update()
  assert a.result['equilibrium'] and str(a.entries['x']['state'])=='disabled'
  assert len(a.equilibrium_tree.get_children())>=40
  titles=[a.notebook.tab(t,'text') for t in a.notebook.tabs()]
  assert 'Esito' not in titles and titles[0]=='Schema' and titles[1:3]==['Grandezze','Equilibrio N-M'] and len(a.esito.righe)>0
  assert a.notebook.tab(a.equilibrium_tree.master,'state')=='normal'
  import tkinter.font as font
  f=font.Font(font=__import__('tkinter').ttk.Style(a).lookup('Treeview','font'))
  for tree in list(a.trees.values())+[a.intertree,a.equilibrium_tree]:
   for item in tree.get_children():
    assert tree.column('status','width')>=f.measure(tree.set(item,'status'))+10
    if 'section' not in tree.item(item,'tags'):assert tree.column('#0','width')>=f.measure(tree.item(item,'text'))+10
  a.vars['MEd'].set('1000');assert not a.recalculate() and a.result is None
 finally:a.destroy()
 return True
if __name__=='__main__':print(run())
