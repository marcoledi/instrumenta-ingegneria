from standard_comune import FixedInputPane,standardizza
import tkinter as tk
from tkinter import ttk,messagebox,filedialog
import os,sys,json,math
from campi import FIELDS,DEFAULTS,GROUPS
from calc_engine import calculate,InputError,MODES,COMMON_ROWS,HEAD_ROWS
from schema import draw
BG='#f4f6f9';BLUE='#1a4d7a';HEADER='#10233a'
def resource(name):return os.path.join(getattr(sys,'_MEIPASS',os.path.dirname(__file__)),name)
def enable_dpi():
 try:
  import ctypes
  ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID('Marco.LunghezzaAncoraggio.1_2')
 except (AttributeError,OSError):pass
 try:
  import ctypes
  f=ctypes.windll.user32.SetProcessDpiAwarenessContext;f.argtypes=[ctypes.c_void_p];f.restype=ctypes.c_bool
  if f(ctypes.c_void_p(-4)):return
 except Exception:pass
 try:
  import ctypes
  ctypes.windll.shcore.SetProcessDpiAwareness(1)
 except Exception:pass
def fmt(v):
 if isinstance(v,bool):return 'OK' if v else 'NON OK'
 if isinstance(v,str):return v
 return f'{v:,.3f}'.replace(',','X').replace('.',',').replace('X','.') if math.isfinite(v) else '—'
SHORT={'PERSISTENTE/TRANSITORIA':'PERSIST./TRANS.','Ancoraggio con uncino o piega standard in trazione':'Standard in trazione','Ancoraggio con piega o uncino in trazione':'Generale in trazione','Ancoraggio con piega o uncino in compressione':'In compressione','CALCOLO DETTAGLIATO 11.4.7(2)-(3)':'CALCOLO DETTAGLIATO','SINGOLA/Gruppo con distanze sufficienti':'DISTANZE ADEGUATE','SINGOLA vicino ad angolo':'VICINO ANGOLO','GRUPPO lungo bordo con sx ridotto':'GRUPPO SX RIDOTTO'}
INPUT_LABELS={
 'available':'lbd,prov — lunghezza disponibile', 'total_available':'lbd,tot,prov — lunghezza lungo asse',
 'cx':'cx — copriferro laterale','cy':'cy — copriferro ortogonale','cs':'cs — interferro netto',
 'phi_t':'ϕt — diametro armatura trasversale','phi_c':'ϕc — diametro confinamento','nc':'nc — gambe efficaci di confinamento',
 'nb':'nb — barre sulla superficie di splitting','sc':'sc — passo confinamento','pressure':'σccd — compressione sullo splitting',
 'bend_standard':'Uncino standard conforme a Fig. 11.6?', 'bend_free':'Superfici libere perpendicolari ≥ 3,5ϕ?',
 'end_free':'Distanza estremità-superficie ≥ 5ϕ?', 'head_available':'lbd,testa,prov — lunghezza oltre testa',
 'Nsd':'Nsd — forza sulla singola barra','fck':'fck — resistenza caratteristica cls',
 'cyb':'cyb — copriferro in zona piega', 'fck_ref':'fck,ref — resistenza di riferimento'}
class App(tk.Tk):
 def __init__(self):
  super().__init__();self.title('Verifica lunghezza di ancoraggio barre');self.geometry('1480x920');self.minsize(1100,720);self.configure(bg=BG);self.tk.call('tk','scaling',self.winfo_fpixels('1i')/72)
  self.vars={};self.widgets={};self.loading=True;self.pending=None;self.result=None;self.labels={};self.outcomes={};self.details={};self.entries=[];self.scroll_canvases=[];self.input_inners=[];self.scale=1.
  style=ttk.Style(self);style.theme_use('clam');style.configure('.',font=('Segoe UI',10),background=BG);style.configure('TFrame',background=BG);style.configure('TLabel',background=BG);style.configure('TEntry',selectbackground='#d9e8fa',selectforeground='#10233a');style.configure('TCombobox',selectbackground='#d9e8fa',selectforeground='#10233a')
  style.configure('Blue.TLabelframe',bordercolor='#a9b6c6',borderwidth=1,relief='solid');style.configure('Blue.TLabelframe.Label',foreground=BLUE,font=('Segoe UI',10,'bold'));style.configure('Even.TLabel',background='#e8eef5');style.configure('Odd.TLabel',background='#f7f9fc')
  self.iconbitmap(resource('assets/icona.ico'))
  menu=tk.Menu(self);f=tk.Menu(menu,tearoff=0)
  for title,fn in [('Nuovo',self.defaults),('Apri dati',self.open),('Salva dati',self.save),('Relazione di calcolo',self.report),('Esci',self.destroy)]:f.add_command(label=title,command=fn)
  menu.add_cascade(label='File',menu=f);m=tk.Menu(menu,tearoff=0);m.add_command(label='Calcola',command=self.recalc);menu.add_cascade(label='Calcolo',menu=m);q=tk.Menu(menu,tearoff=0);q.add_command(label='Informazioni',command=lambda:messagebox.showinfo('Informazioni','Lunghezza di ancoraggio v1.3\nUNI EN 1992-1-1:2024 §§11.4.2–11.4.4 e 11.4.7\nIng. Febbo Marco',parent=self));menu.add_cascade(label='?',menu=q);self.configure(menu=menu)
  head=tk.Frame(self,bg=HEADER,padx=12,pady=5);head.pack(fill='x')
  self.logo_source=tk.PhotoImage(file=resource('assets/logo.png'));self.logo=self.logo_source.subsample(max(1,self.logo_source.width()//32))
  tk.Label(head,image=self.logo,bg=HEADER).pack(side='left',padx=(0,10))
  tk.Label(head,text='Verifica della lunghezza di ancoraggio delle barre',font=('Segoe UI Semibold',12),fg='white',bg=HEADER).pack(side='left')
  tk.Label(head,text='   |   Ing. Febbo Marco',font=('Segoe UI',10,'italic'),fg='#c8d8ea',bg=HEADER).pack(side='left')
  bar=ttk.Frame(self,padding=8);bar.pack(fill='x')
  for title,fn in [('Calcola',self.recalc),('Apri dati',self.open),('Salva dati',self.save),('Relazione di calcolo',self.report)]:ttk.Button(bar,text=title,command=fn).pack(side='left',padx=(0,8))
  pane=FixedInputPane(self);self.input_pane=pane;pane.pack(fill='both',expand=True,padx=10,pady=5);left=ttk.Frame(pane,width=505);right=ttk.Frame(pane);pane.add(left,weight=0);pane.add(right,weight=1)
  self.inputs=ttk.Notebook(left);self.inputs.pack(fill='both',expand=True)
  confkeys=['conf','phi_t','st','phi_c','nc','nb','sc','pressure'];groups=[[k for k in GROUPS[0] if k not in confkeys],confkeys,*GROUPS[1:]]
  for title,keys in zip(['Dati','Conf.','Fasci','Pieghe','Teste','Param.'],groups):
   tab=ttk.Frame(self.inputs);self.inputs.add(tab,text=title);inner=self.scroll(tab,490)
   for row,key in enumerate(keys):
    meta=FIELDS[key];label=meta['label']
    if key=='Nsd':label='Nsd — Forza sulla singola barra'
    ttk.Label(inner,text=INPUT_LABELS.get(key,label)).grid(row=row,column=0,sticky='w',pady=4,padx=(0,10));var=tk.StringVar();self.vars[key]=var
    if meta['choices']:widget=ttk.Combobox(inner,textvariable=var,values=[SHORT.get(x,x) for x in meta['choices']],state='readonly',width=1)
    else:widget=tk.Entry(inner,textvariable=var,width=1,justify='right',font=('Segoe UI',10),relief='flat',bd=0,highlightthickness=1,highlightbackground='#a6a6a6',highlightcolor=BLUE,selectbackground='#c8def4',selectforeground='#10233a');self.entries.append(widget);widget.bind('<Up>',lambda e:self.navigate(e,-1));widget.bind('<Down>',lambda e:self.navigate(e,1))
    inner.columnconfigure(1,minsize=150);widget.grid(row=row,column=1,sticky='ew');ttk.Label(inner,text=meta['unit'],width=6).grid(row=row,column=2,sticky='w',padx=5);self.widgets[key]=widget;var.trace_add('write',self.edited)
   inner.columnconfigure(0,weight=1);self.input_inners.append(inner)
   note={'Dati':'Nsd e σsd si riferiscono alla singola barra anche nella verifica del fascio.','Conf.':'Il confinamento è utilizzabile solo nelle disposizioni del §11.4.2(5), con armatura efficace rispetto alla superficie di splitting.','Pieghe':'lbd,tot,prov è usato solo con Generale in trazione e misura la lunghezza lungo l’asse della barra. Standard in trazione e compressione usano lbd,prov nella scheda Dati.', 'Param.':'Valori klb e nσ raccomandati dalla norma: verificare l’Appendice Nazionale. th è inizialmente pari al diametro della barra e va controllato sul dettaglio reale. ktc = 1 richiede le condizioni del §5.1.6(1). fyk e γS servono al controllo σsd ≤ fyd.','Teste':'ddg = 16 mm + Dlower (dimensione inferiore dell’aggregato più grosso), non il diametro massimo dell’aggregato. Disposizione: la barra singola richiede ax ≥ 2ay + 1,2ϕh, il gruppo lungo bordo sx ≥ 4ay e ax ≥ 2ay (§11.4.7(2)).'}
   if title in note:ttk.Label(inner,text=note[title],wraplength=455,foreground=BLUE).grid(row=40,column=0,columnspan=3,sticky='w',pady=18)
  self.nb=ttk.Notebook(right);self.nb.pack(fill='both',expand=True)
  from pannello_esito import PannelloEsito
  self.esiti={}
  tab=ttk.Frame(self.nb,padding=8);self.nb.add(tab,text='Schema');self.diagram_mode=tk.StringVar(value=MODES[0].replace("diritte","dritte"));select=ttk.Combobox(tab,textvariable=self.diagram_mode,values=[m.replace("diritte","dritte") for m in MODES],state='readonly',width=25);select.pack(anchor='w',pady=(0,6));select.bind('<<ComboboxSelected>>',lambda e:self.redraw());self.canvas=tk.Canvas(tab,bg='white',highlightthickness=1,highlightbackground='#ccd2da');self.canvas.pack(fill='both',expand=True);self.canvas.bind('<Configure>',lambda e:self.redraw())
  for mode,title in zip(MODES,['Barre dritte','Fasci','Pieghe/uncini','Barre con testa']):
   tab=ttk.Frame(self.nb);self.nb.add(tab,text=title);inner=self.scroll(tab,860)
   esito=PannelloEsito(inner,titolo='Sfruttamento — EC2:2024 §11.4',compatto=True);esito.grid(row=0,column=0,sticky='ew',pady=(0,8));self.esiti[mode]=esito  # barre in cima alla scheda
   box=ttk.LabelFrame(inner,text=title,padding=10,style='Blue.TLabelframe');box.grid(row=1,column=0,sticky='ew');inner.columnconfigure(0,weight=1)
   labels={}
   for row,(key,label,unit) in enumerate(HEAD_ROWS if mode==MODES[3] else COMMON_ROWS):
    line=tk.Frame(box,bg='#e8eef5' if row%2==0 else '#f7f9fc',highlightbackground='#d1d8e0',highlightthickness=1)
    line.grid(row=row,column=0,sticky='ew');line.columnconfigure(0,weight=1)
    ttk.Label(line,text=label,style='Even.TLabel' if row%2==0 else 'Odd.TLabel').grid(row=0,column=0,sticky='w',padx=6,pady=3)
    value=ttk.Label(line,text='—',width=17,anchor='e',style='Even.TLabel' if row%2==0 else 'Odd.TLabel');value.grid(row=0,column=1,padx=12,sticky='e')
    ttk.Label(line,text=unit,width=6,style='Even.TLabel' if row%2==0 else 'Odd.TLabel').grid(row=0,column=2,sticky='w');labels[key]=value
   box.columnconfigure(0,weight=1)
   out=ttk.Label(inner,text='—',font=('Segoe UI',12,'bold'));out.grid(row=2,column=0,sticky='w',pady=(14,4));self.outcomes[mode]=out
   details=ttk.Label(inner,text='',wraplength=730,foreground=BLUE);details.grid(row=3,column=0,sticky='w',pady=10);self.details[mode]=details;self.labels[mode]=labels
  self.status=tk.StringVar();ttk.Label(self,textvariable=self.status,padding=7,relief='sunken').pack(fill='x');self.bind('<F5>',lambda e:self.recalc());self.defaults()
  from adattamento_monitor import MonitorAdapter
  self.monitor_adapter=MonitorAdapter(self)
  standardizza(self)
 def scroll(self,tab,width):
  canvas=tk.Canvas(tab,bg=BG,width=width,highlightthickness=0);self.scroll_canvases.append(canvas);sb=ttk.Scrollbar(tab,orient='vertical',command=canvas.yview);canvas.configure(yscrollcommand=sb.set);sb.pack(side='right',fill='y');canvas.pack(fill='both',expand=True);inner=ttk.Frame(canvas,padding=12);win=canvas.create_window((0,0),window=inner,anchor='nw');inner.bind('<Configure>',lambda e:canvas.configure(scrollregion=canvas.bbox('all')));canvas.bind('<Configure>',lambda e:canvas.itemconfigure(win,width=e.width));canvas.bind('<MouseWheel>',lambda e:canvas.yview_scroll(-int(e.delta/120),'units'));return inner
 def navigate(self,event,direction):
  i=self.entries.index(event.widget)
  for offset in range(1,len(self.entries)+1):
   nxt=self.entries[(i+direction*offset)%len(self.entries)]
   if str(nxt.cget('state'))!='disabled':nxt.focus_set();nxt.selection_range(0,'end');break
  return 'break'
 def values(self):
  reverse={short:original for original,short in SHORT.items()};return {k:reverse.get(v.get(),v.get()) if FIELDS[k]['choices'] else v.get().strip().replace(',','.') for k,v in self.vars.items()}
 def states(self):
  def state(k,on):self.widgets[k].configure(state=('readonly' if FIELDS[k]['choices'] else 'normal') if on else 'disabled')
  for k in ['phi_t','st','phi_c','nc','nb','sc','pressure']:state(k,self.vars['conf'].get()=='SI')
  shape=self.vars['head_shape'].get()
  for k,kind in [('dh','TESTA CIRCOLARE'),('ah','TESTA QUADRATA'),('ah_rect','TESTA RETTANGOLARE'),('bh_rect','TESTA RETTANGOLARE')]:state(k,shape==kind)
  state('total_available',self.vars['bend_mode'].get()=='Generale in trazione');state('bend_standard',self.vars['bend_mode'].get()=='Standard in trazione');state('bend_free',self.vars['bend_mode'].get()=='In compressione');state('head_available',self.vars['head_method'].get()!='CALCOLO SEMPLIFICATO');state('end_free',self.vars['state'].get()=='COMPRESSIONE')
 def edited(self,*args):
  if self.loading:return
  self.states()
  if self.pending:self.after_cancel(self.pending)
  self.pending=self.after(350,lambda:self.recalc(False))
 def set_values(self,data):
  if self.pending:self.after_cancel(self.pending);self.pending=None
  self.loading=True
  data={**DEFAULTS,**data}  # LAN-05: i campi mancanti dei progetti precedenti prendono il valore iniziale
  for k,var in self.vars.items():var.set(SHORT.get(data[k],data[k]) if FIELDS[k]['choices'] else str(data[k]).replace('.',','))
  self.loading=False;self.states();self.recalc(False)
 def defaults(self):self.set_values(DEFAULTS)
 def recalc(self,show=True):
  if self.pending:self.after_cancel(self.pending);self.pending=None
  try:self.result=calculate(self.values())
  except (ValueError,OverflowError) as ex:
   self.result=None
   for mode in MODES:
    self.outcomes[mode].configure(text='Dati incompleti o non validi',foreground='#b30000');self.details[mode].configure(text='')
    for label in self.labels[mode].values():label.configure(text='—')
   for e in self.esiti.values():e.svuota('Dati incompleti o non validi')
   self.status.set('Correggere gli input: '+str(ex));self.redraw()
   if show:messagebox.showerror('Input',str(ex),parent=self)
   return False
  for mode in MODES:
   r=self.result['results'][mode]
   for key,label in self.labels[mode].items():label.configure(text=fmt(r[key]) if key in r else '—')
   if 'error' in r:self.outcomes[mode].configure(text='VERIFICA NON DISPONIBILE',foreground='#b30000');self.details[mode].configure(text=r['error'])
   else:
    self.outcomes[mode].configure(text='VERIFICA SODDISFATTA' if r['ok'] else 'VERIFICA NON SODDISFATTA',foreground='#0a7a2a' if r['ok'] else '#b30000')
    self.details[mode].configure(text='\n'.join([k+': '+fmt(value) for k,value in r.get('conditions',{}).items()]+['Avviso: '+a for a in r.get('avvisi',[])]))
  self.update_esito()
  self.status.set('Calcoli aggiornati');self.redraw();return True
 def update_esito(self):
  """Barre di sfruttamento (stile mensole tozze) in cima a ogni scheda: verifica del tipo di ancoraggio, condizioni delle teste e σsd ≤ fyd."""
  from pannello_esito import riga
  s,f=self.result['sigma'],self.result['fyd']
  acciaio=riga('σsd ≤ fyd (tolleranza 0,1 %, §11.4.2(2))',s,f,'MPa',dec=1,eta=s/f,ok=s<=f*1.001)  # stessa tolleranza del motore (LAN-04)
  for mode,title in zip(MODES,['Barre dritte','Fasci','Pieghe/uncini','Barre con testa']):
   r=self.result['results'][mode];righe=[]
   if 'error' in r:self.esiti[mode].mostra([riga(title,None,None,'mm',stato='NON DISPONIBILE'),acciaio]);continue
   if mode==MODES[3] and r.get('simplified'):righe.append(riga(title+' — σsd ≤ σ′sd della testa',r['sigma'],r['capacity'],'MPa',dec=1,ok=r['ok']))
   elif mode==MODES[3]:righe.append(riga(title+' — lunghezza aggiuntiva',r.get('required'),r.get('available'),'mm',dec=0,ok=r['ok']))
   else:righe.append(riga(title+' — lbd',r.get('required'),r.get('available'),'mm',dec=0,ok=r['ok']))
   if mode==MODES[3] and r.get('conditions'):
    c=all(r['conditions'].values());righe.append(riga('Barre con testa — condizioni §11.4.7',None,None,'—',ok=c,stato='OK' if c else 'NON OK'))
   self.esiti[mode].mostra(righe+[acciaio])
 def redraw(self):draw(self.canvas,self.result,self.diagram_mode.get().replace("dritte","diritte"))
 def open(self):
  path=filedialog.askopenfilename(filetypes=[('Dati ancoraggio barre','*.vlab')],parent=self)
  if not path:return
  try:
   with open(path,encoding='utf-8-sig') as f:data={**DEFAULTS,**json.load(f)['input']}
   calculate(data);self.set_values(data)
  except (OSError,ValueError,KeyError) as ex:messagebox.showerror('Apertura',str(ex),parent=self)
 def save(self):
  if not self.recalc():return
  path=filedialog.asksaveasfilename(defaultextension='.vlab',filetypes=[('Dati ancoraggio barre','*.vlab')],parent=self)
  if path:
   try:
    with open(path,'w',encoding='utf-8') as f:json.dump({'version':1,'input':self.result['input']},f,ensure_ascii=False,indent=2)
   except OSError as ex:messagebox.showerror('Salvataggio',str(ex),parent=self)
 def report(self):
  if not self.recalc():return
  path=filedialog.asksaveasfilename(defaultextension='.docx',filetypes=[('Relazione Word','*.docx')],parent=self)
  if path:
   try:
    from relazione import export_report
    export_report(path,self.result);self.status.set('Relazione salvata: '+path)
   except OSError as ex:messagebox.showerror('Relazione',str(ex),parent=self)
if __name__=='__main__' and '--verify-standard' in sys.argv:
    from verifica_standard import check
    check(sys.argv[sys.argv.index('--verify-standard')+1])
    sys.exit(0)
if __name__=='__main__':
 if '--self-test' in sys.argv:
  import verifica_programma
  from verifica_ui import run
  from pathlib import Path
  Path(sys.argv[sys.argv.index('--self-test')+1]).write_text(json.dumps(run(),ensure_ascii=False,indent=2),encoding='utf-8')
  sys.exit(0)
 enable_dpi();app=App()
 if '--smoke-test' in sys.argv:
  assert app.result and all(r.get('ok') is not None for r in app.result['results'].values());app.update();app.after(500,app.destroy)
 app.mainloop()
