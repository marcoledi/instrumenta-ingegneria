from verifica_standard import create
m,a,root=create()
try:
 root.after(150,root.quit);root.mainloop()
 a._site_vars['provincia'].set('Trieste');root.update();assert a.vars[a.current]['zone'].get().startswith('8 ')
 a._site_vars['provincia'].set('Bologna');root.update();assert a.vars[a.current]['zone'].get().startswith('2 ')
 a._site_vars['ambito'].set('Isola minore / mare aperto');root.update();assert a.vars[a.current]['zone'].get().startswith('9 ')
 assert 'returns' in a.canvases
 tabs=[a.output_tabs.tab(t,'text') for t in a.output_tabs.tabs()];assert tabs.count('PROFILI')==1 and 'PERIODO DI RITORNO' not in tabs
finally:root.destroy()
print('PASS: localizzazione, eccezioni Trieste/isole minori e profili unificati')
