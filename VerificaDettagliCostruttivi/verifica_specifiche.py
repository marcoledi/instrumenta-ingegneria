from calc_engine import calculate,DEFAULT
from verifica_standard import create
r=calculate('Pareti',DEFAULT['Pareti']);v={x['key']:x['value'] for x in r['derived']}
assert v['bw,min']==150 and r['ok']
assert not calculate('Pareti',dict(DEFAULT['Pareti'],b=140,c=20))['ok']
assert not calculate('Pareti',dict(DEFAULT['Pareti'],s_v=350))['ok']
assert not calculate('Pareti',dict(DEFAULT['Pareti'],legature=8))['ok']
try:calculate('Pareti',dict(DEFAULT['Pareti'],zona_dissipativa='Sì'))
except ValueError:pass
else:raise AssertionError('Zona dissipativa accettata senza verifica')
m,a,root=create();errors=[];root.report_callback_exception=lambda k,v,t:errors.append(str(v))
try:
 for typ in DEFAULT:
  a.typevar.set(typ);a.change_type();root.update();a.draw_all();root.update()
  assert a.result is not None,typ
  assert all(cv.find_all() for key,cv in a.canvases.items() if cv.winfo_ismapped()),typ
 assert not errors,errors
finally:root.destroy()
print('PASS: pareti, soglie e rifiuto zona dissipativa; schemi di tutti i moduli')
