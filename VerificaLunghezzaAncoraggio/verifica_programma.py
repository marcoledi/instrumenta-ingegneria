import json,math
from pathlib import Path
from calc_engine import calculate,MODES,InputError
from campi import DEFAULTS
r=calculate(DEFAULTS)
expected=json.loads(Path(__file__).with_name('regressione.json').read_text(encoding='utf-8'))
for mode,values in expected.items():
 for key,value in values.items():
  assert math.isclose(r['results'][mode][key],value,rel_tol=1e-10,abs_tol=1e-10),(mode,key)
def changed(**kw):return calculate(dict(DEFAULTS,**kw))['results']
assert changed(Nsd=0)[MODES[0]]['required']==160
assert not changed(Nsd=200)[MODES[3]]['ok']
assert changed(bond='SCARSA')[MODES[0]]['required']>r['results'][MODES[0]]['required']
assert changed(conf='SI')[MODES[0]]['required']<r['results'][MODES[0]]['required']
assert 'error' in changed(head_th=0)[MODES[3]]
try:calculate(dict(DEFAULTS,phi=0))
except InputError:pass
else:raise AssertionError('Diametro nullo accettato')
print('Regressione numerica e casi limite: OK')
