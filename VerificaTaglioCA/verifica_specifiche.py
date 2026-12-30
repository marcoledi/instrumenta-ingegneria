import math
from calc_engine import calculate,DEFAULT_INPUTS
from angolo_equilibrio import theta_equilibrio
checks=0
base=calculate(DEFAULT_INPUTS);ratio=base['VRcd']/base['VRsd']*(1+base['ctg_theta']**2)
for q in (2,3,5,6):
 step=DEFAULT_INPUTS['B34']*(1+q)/ratio
 p=dict(DEFAULT_INPUTS,B34=step);r=calculate(p);angle=theta_equilibrio(r)
 if angle is not None:
  rr=calculate(dict(p,B37=1/math.tan(math.radians(angle))))
  assert math.isclose(rr['VRcd'],rr['VRsd'],rel_tol=1e-11),(angle,rr['VRcd'],rr['VRsd'])
  checks+=1
assert checks>0
assert theta_equilibrio({'VRsd':0,'VRcd':1,'ctg_theta':1}) is None
print('PASS: uguaglianza verificata nel motore per',checks,'angoli; caso non disponibile')
