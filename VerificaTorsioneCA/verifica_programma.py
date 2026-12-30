"""Controlli di regressione ripetibili con la sola libreria standard."""
import json,math
from pathlib import Path
from calc_engine import calculate,InputError
from campi import DEFAULTS
def verify():
 checks=0
 for case in json.loads(Path(__file__).with_name('riferimento.json').read_text(encoding='utf-8')):
  result=calculate(case['input'])
  for key,expected in case['expected'].items():
   value=result[key]
   if isinstance(expected,(float,int)) and not isinstance(expected,bool):assert math.isclose(value,expected,rel_tol=1e-10,abs_tol=1e-9),(key,value,expected)
   else:assert value==expected,(key,value,expected)
   checks+=1
 for key,value in [('b',0),('h',-1),('s',0),('theta',90),('VRcd',0),('c',450),('n_top',2.5),('fck',float('nan')),('n_s',0)]:
  try:calculate(dict(DEFAULTS,**{key:value}))
  except InputError:pass
  else:raise AssertionError(key)
 assert not calculate(dict(DEFAULTS,theta=20))['angle_ok']
 assert calculate(dict(DEFAULTS,theta=math.degrees(math.atan(.4))))['angle_ok']
 assert calculate(dict(DEFAULTS,TEd=0,VEd=0))['ok']
 assert not calculate(dict(DEFAULTS,n_top=1))['corners_ok']
 assert not calculate(dict(DEFAULTS,VEd=250))['interaction_ok']
 return checks
if __name__=='__main__':print('PASS:',verify(),'confronti e casi limite')
