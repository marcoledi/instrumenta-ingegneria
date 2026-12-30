"""Controlli della candidata e diagnostica del codice congelato."""
import json,csv,sys,time,tempfile,zipfile,inspect,importlib
from pathlib import Path
import tkinter as tk
from tkinter import ttk,filedialog,messagebox
from standard_comune import FixedInputPane,widgets
GUI='gui_app'

def create():
 m=importlib.import_module(GUI)
 for name in ('abilita_alta_risoluzione','enable_dpi','high_dpi'):
  if callable(getattr(m,name,None)):getattr(m,name)();break
 for name in ('MensoleApp','PunzonamentoApp','ShearCheckApp','AncoraggiApp','TaglioCircolareApp','Launcher','App'):
  cls=getattr(m,name,None)
  if cls:
   if issubclass(cls,tk.Misc):a=cls();root=a
   else:root=tk.Tk();a=cls(root)
   if name=='Launcher':
    for mode in ('surface','beam'):a.open_mode(mode)
   return m,a,root
 raise AssertionError('Classe applicativa non individuata')

def check(directory=None):
 m,a,root=create();errors=[];root.report_callback_exception=lambda kind,value,tb:errors.append(str(value))
 output=Path(directory) if directory else Path(tempfile.mkdtemp(prefix='serie_standard_'))
 output.mkdir(parents=True,exist_ok=True)
 original={name:getattr(filedialog,name) for name in ('asksaveasfilename','askopenfilename')}
 original_messages={name:getattr(messagebox,name) for name in ('showinfo','showerror','askyesno')}
 messagebox.showinfo=lambda *x,**kw:None
 messagebox.showerror=lambda *x,**kw:errors.append(str(x))
 messagebox.askyesno=lambda *x,**kw:True
 produced=[];windows=[a]+list(getattr(a,'windows',{}).values())
 try:
  for _ in range(4):root.update();time.sleep(.08)
  for index,app in enumerate(windows):
   r=getattr(app,'root',app);r.update()
   assert getattr(r,'_standard_applied',False)
   panes=[w for w in widgets(r) if isinstance(w,FixedInputPane)]
   if app is a and hasattr(a,'windows'):continue
   assert panes,'Pannello input fisso non trovato'
   for pane in panes:
    assert len(pane.panes())==2 and pane.winfo_class()=='TFrame'
   for w in widgets(r):
    if isinstance(w,ttk.Notebook):
     assert not any('riferiment' in w.tab(t,'text').lower() and 'not' in w.tab(t,'text').lower() for t in w.tabs())
    if isinstance(w,(ttk.Button,tk.Button)) and w.winfo_ismapped():
     text=str(w.cget('text')).lower()
     assert not text.startswith(('calcola','salva dati','apri dati','esporta csv','relazione')),(text,w)
   for kind,names,ext in [('dati',('save','_salva_progetto_come'),'.json'),('csv',('export_csv','_export_csv','export'),'.csv'),('word',('report','_export_word'),'.docx')]:
    action=next((getattr(app,n) for n in names if callable(getattr(app,n,None))),None)
    if action is None:continue
    dest=output/f'{index}_{kind}{ext}'
    filedialog.asksaveasfilename=lambda *args,**kw:str(dest)
    action();r.update()
    assert dest.exists(),(kind,'file non generato',errors)
    assert dest.stat().st_size>0
    if kind=='word':
     with zipfile.ZipFile(dest) as z:assert z.testzip() is None and 'word/document.xml' in z.namelist()
    if kind=='csv':
     with dest.open(encoding='utf-8-sig') as f:assert len(list(csv.reader(f,delimiter=';')))>1
    produced.append({'window':index,'kind':kind,'file':dest.name,'bytes':dest.stat().st_size})
    if kind=='dati':
     # Riapertura con la stessa funzione UI, senza manipolare lo schema dei dati.
     filedialog.askopenfilename=lambda *args,**kw:str(dest)
     action_open=next((getattr(app,n) for n in ('open','load','_apri_progetto') if callable(getattr(app,n,None))),None)
     if action_open:action_open();r.update()
  assert not errors,errors
  report={'status':'PASS','frozen':bool(getattr(sys,'frozen',False)),'windows':len(windows),'exports':produced,'callback_errors':errors}
  (output/'esito_standard.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf-8')
  print('PASS standard:',len(windows),'finestre;',len(produced),'salvataggi/esportazioni; frozen=',report['frozen'])
  return report
 finally:
  for k,v in original.items():setattr(filedialog,k,v)
  for k,v in original_messages.items():setattr(messagebox,k,v)
  root.destroy()

if __name__=='__main__':check(sys.argv[1] if len(sys.argv)>1 else None)
