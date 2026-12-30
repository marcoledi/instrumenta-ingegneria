from verifica_standard import create
m,a,root=create()
try:
 root.after(150,root.quit);root.mainloop();a.vars['mode'].set('Ponti');a.recalc();root.update()
 assert 'bridge_comune' in a.vars and 'comune' in a.vars
 a.vars['bridge_province'].set('Pescara');root.update()
 assert 'Pescara' in a.widgets['bridge_comune'].cget('values')
 tabs=[a.tabs.tab(t,'text').lower() for t in a.tabs.tabs()]
 assert not any('schema' in t or 'combinazioni' in t or 'riferiment' in t for t in tabs)
 assert len(a.trees['Componenti'].get_children())>=16
finally:root.destroy()
print('PASS: comune filtrato, schede accorpate, combinazioni separate nelle componenti')
