import tkinter as tk
from tkinter import ttk,filedialog,messagebox
import json,os,sys,math,csv
from versione import VERSIONE
from campi import FIELDS,DEFAULTS
from calc_engine import calculate,InputError,DERIVED,RESISTANCES,INTERACTION
from schema import draw
BG='#f4f6f9'; BLUE='#1a4d7a'; HEADER='#10233a'

def resource(name):return os.path.join(getattr(sys,'_MEIPASS',os.path.dirname(__file__)),name)

def enable_dpi():
 try:
  import ctypes
  ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID("MarcoFebbo.VerificaTorsioneCA.1_6")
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

def fmt(x):
 if isinstance(x,bool):return 'OK' if x else 'NON OK'
 if isinstance(x,str):return x
 if not math.isfinite(x):return '∞'
 return f'{x:,.3f}'.replace(',','X').replace('.',',').replace('X','.')

class ScrollFrame(ttk.Frame):
 def __init__(self,parent):
  super().__init__(parent);self.canvas=tk.Canvas(self,bg=BG,highlightthickness=0);self.scroll=ttk.Scrollbar(self,orient='vertical',command=self.canvas.yview)
  self.canvas.configure(yscrollcommand=self.scroll.set);self.scroll.pack(side='right',fill='y');self.canvas.pack(fill='both',expand=True)
  self.inner=ttk.Frame(self.canvas,padding=8);self.win=self.canvas.create_window((0,0),window=self.inner,anchor='nw')
  self.inner.bind('<Configure>',lambda e:self.canvas.configure(scrollregion=self.canvas.bbox('all')))
  self.canvas.bind('<Configure>',lambda e:self.canvas.itemconfigure(self.win,width=e.width))
  self.canvas.bind('<MouseWheel>',lambda e:self.canvas.yview_scroll(-int(e.delta/120),'units'))
 def wheel(self,e):self.canvas.yview_scroll(-int(e.delta/120),'units');return 'break'

class App(tk.Tk):
 def __init__(self):
  super().__init__();self.title('Verifica torsione sezioni in c.a. — v'+VERSIONE);self.geometry('1320x860');self.minsize(900,600);self.configure(bg=BG)
  self.scala=1.;self.tk.call('tk','scaling',self.winfo_fpixels('1i')/72);self.vars={};self.res=None;self.pending=None;self.loading=True;self.labels={};self.entries=[];self.input_widgets={};self.input_pages=[]
  st=ttk.Style(self);st.theme_use('clam');st.configure('.',font=('Segoe UI',10),background=BG);st.configure('TFrame',background=BG);st.configure('TLabel',background=BG)
  st.configure('TLabelframe.Label',foreground=BLUE,font=('Segoe UI',10,'bold'));st.configure('Section.TLabel',foreground=BLUE,font=('Segoe UI',10,'bold'))
  st.configure('Input.TEntry',padding=(8,3),selectbackground='#d9e8fa',selectforeground=HEADER);st.configure('Input.TCombobox',padding=(8,3))
  for name,color in [('RowEven.TLabel','#e8eff6'),('RowOdd.TLabel','white')]:st.configure(name,background=color,padding=(7,4))
  self.iconbitmap(default=resource('assets/icona.ico'))
  self.window_icon=tk.PhotoImage(file=resource('assets/logo64.png'));self.iconphoto(True,self.window_icon)
  menu=tk.Menu(self);f=tk.Menu(menu,tearoff=0)
  for title,fn in [('Nuovo',self.defaults),('Apri dati',self.open),('Salva dati',self.save),('Esporta CSV',self.export_csv),('Relazione di calcolo',self.report),('Esci',self.destroy)]:f.add_command(label=title,command=fn)
  menu.add_cascade(label='File',menu=f);m=tk.Menu(menu,tearoff=0);m.add_command(label='Calcola',command=self.recalc);menu.add_cascade(label='Calcolo',menu=m)
  q=tk.Menu(menu,tearoff=0);q.add_command(label='Informazioni',command=lambda:messagebox.showinfo('Informazioni','Verifica torsione CA v'+VERSIONE+'\nNTC 2018 §4.1.2.3.6\nIng. Febbo Marco\nSezioni rettangolari piene o cave a quattro spessori.',parent=self));menu.add_cascade(label='?',menu=q);self.configure(menu=menu)
  head=tk.Frame(self,bg=HEADER,padx=12,pady=4);head.pack(fill='x');self.logo=tk.PhotoImage(file=resource('assets/logo32.png'))
  self.logo_label=tk.Label(head,image=self.logo,bg=HEADER,bd=0);self.logo_label.pack(side='left',padx=(0,10))
  tk.Label(head,text='Verifica a torsione di sezioni in c.a.',font=('Segoe UI Semibold',12),fg='white',bg=HEADER).pack(side='left')
  tk.Label(head,text='   |   Ing. Febbo Marco',font=('Segoe UI',10,'italic'),fg='#c8d8ea',bg=HEADER).pack(side='left')
  self.main=ttk.Frame(self);self.main.pack(fill='both',expand=True,padx=10,pady=5)
  self.main.rowconfigure(0,weight=1);self.main.columnconfigure(1,weight=1)
  self.left=ttk.Frame(self.main);self.left.grid(row=0,column=0,sticky='nsew')
  right=ttk.Frame(self.main);right.grid(row=0,column=1,sticky='nsew',padx=(8,0))
  ttk.Label(self.left,text='DATI DI INPUT',style='Section.TLabel',padding=6).pack(anchor='w')
  inputs=ttk.Notebook(self.left);inputs.pack(fill='both',expand=True)
  groups=[('Azioni e geometria',['TEd','VEd','VRcd','theta','tipo_sezione','b','h','c','t_top','t_bottom','t_left','t_right']),('Materiali',['fck','alpha_cc','gamma_c','fyk','gamma_s']),('Armature',['phi_s','n_s','s','phi_top','n_top','phi_bottom','n_bottom','phi_side','n_side'])]
  lookup={k:(label,unit) for k,label,unit in FIELDS}
  short={'TEd':'TEd — Momento torcente','VEd':'VEd — Taglio di progetto','VRcd':'VRcd — Resistenza cls a taglio','theta':'θ — Angolo bielle','b':'b — Larghezza esterna','h':'h — Altezza esterna','c':'c — Bordo-centro barra','fck':'fck — Resistenza cls','fyk':'fyk — Acciaio armature'}
  for title,keys in groups:
   page=ScrollFrame(inputs);inputs.add(page,text=title);self.input_pages.append(page);inner=page.inner;inner.columnconfigure(0,weight=1)
   box=ttk.Labelframe(inner,text=title,padding=(8,6));box.pack(fill='x');box.columnconfigure(0,weight=1)
   for row,k in enumerate(keys):
    var=tk.StringVar();self.vars[k]=var
    if k=='tipo_sezione':
     label,unit='Tipo di sezione','-';ent=ttk.Combobox(box,textvariable=var,values=['Piena','Cava'],state='readonly',width=10,style='Input.TCombobox');ent.bind('<<ComboboxSelected>>',lambda e:self.shape_changed())
    else:
     label,unit=lookup[k];label=short.get(k,label);ent=tk.Entry(box,textvariable=var,width=10,justify='left',font=('Segoe UI',10),background='white',foreground=HEADER,disabledbackground='#edf0f4',disabledforeground='#8b929b',selectbackground='#c4dcf4',selectforeground=HEADER,insertbackground=HEADER,insertwidth=2,borderwidth=0,relief='flat',highlightthickness=1,highlightbackground='#a6a6a6',highlightcolor='#a6a6a6',exportselection=False);self.entries.append(ent)
     ent.bind('<Up>',lambda e:self.navigate(e,-1));ent.bind('<Down>',lambda e:self.navigate(e,1))
    ttk.Label(box,text=label).grid(row=row,column=0,sticky='w',padx=(0,8),pady=3)
    ent.grid(row=row,column=1,sticky='ew',ipady=3 if k!='tipo_sezione' else 0);ttk.Label(box,text=unit,width=5).grid(row=row,column=2,sticky='w',padx=(6,0))
    ent.bind('<MouseWheel>',page.wheel);self.input_widgets[k]=ent;var.trace_add('write',self.edited)
   if title=='Azioni e geometria':ttk.Label(inner,text='VRcd: da verifica a taglio della stessa sezione. c: dal bordo esterno al centro barra. Sezioni cave: NTC richiede pareti di spessore almeno 2c; una parete più sottile è accettata con avviso e t è lo spessore minimo reale.',wraplength=410,foreground=BLUE).pack(fill='x',pady=12)
   if title=='Armature':ttk.Label(inner,text='Barre laterali escluse quelle agli spigoli. n efficaci = 1 indica un braccio della staffa chiusa. Armature assegnate alla torsione.',wraplength=410,foreground=BLUE).pack(fill='x',pady=12)
  self.nb=ttk.Notebook(right);self.nb.pack(fill='both',expand=True);self.canvases=[]
  tab=ttk.Frame(self.nb,padding=8);self.nb.add(tab,text='Schema');tab.columnconfigure((0,1),weight=1);tab.rowconfigure(0,weight=1)
  for i,title in enumerate(['Sezione','Sviluppo longitudinale']):
   box=ttk.Labelframe(tab,text=title,padding=6);box.grid(row=0,column=i,sticky='nsew',padx=4);cv=tk.Canvas(box,bg='white',highlightthickness=1,highlightbackground='#ccd2da');cv.pack(fill='both',expand=True);cv.bind('<Configure>',lambda e:self.redraw());self.canvases.append(cv)
  from pannello_esito import barre_esito
  for title,rows in [('Grandezze derivate',DERIVED),('Verifica torsione',RESISTANCES),('Interazione taglio torsione',INTERACTION)]:
   page=ScrollFrame(self.nb);self.nb.add(page,text=title);inner=page.inner
   ttk.Label(inner,text=title,style='Section.TLabel').pack(anchor='w',pady=(4,8))
   box=ttk.Labelframe(inner,text='Valori calcolati',padding=(8,6));box.pack(fill='x');box.columnconfigure(0,weight=1)
   if title=='Verifica torsione':self.esito=barre_esito(inner,'Sfruttamento — NTC 2018 §4.1.2.3.6',before=box)
   if title=='Interazione taglio torsione':self.esito_int=barre_esito(inner,'Sfruttamento — interazione [4.1.40]',before=box)
   for row,(key,label,unit) in enumerate(rows):
    style='RowEven.TLabel' if row%2==0 else 'RowOdd.TLabel'
    ttk.Label(box,text=label,style=style).grid(row=row,column=0,sticky='nsew',pady=(0,1))
    out=ttk.Label(box,text='—',style=style,width=18,anchor='e',foreground=BLUE);out.grid(row=row,column=1,sticky='nsew',pady=(0,1))
    ttk.Label(box,text=unit,style=style,width=7).grid(row=row,column=2,sticky='nsew',pady=(0,1));self.labels[key]=out
   if title=='Interazione taglio torsione':
    ttk.Label(inner,text='VRcd deve riferirsi alla stessa sezione e allo stesso angolo θ.',wraplength=600).pack(anchor='w',pady=(14,0))
  self.status=tk.StringVar();ttk.Label(self,textvariable=self.status,padding=7,relief='sunken').pack(fill='x');self.bind('<F5>',lambda e:self.recalc());self.bind('<Control-o>',lambda e:self.open());self.bind('<Control-s>',lambda e:self.save());self.defaults();self.update_idletasks()
  from adattamento_monitor import AdattamentoTorsione
  self.monitor_adapter=AdattamentoTorsione(self)
  self.after_idle(self.set_window_icon)
 def set_window_icon(self):
  if sys.platform!='win32':return
  import ctypes
  from ctypes import wintypes
  user=ctypes.windll.user32
  user.GetAncestor.argtypes=[wintypes.HWND,wintypes.UINT];user.GetAncestor.restype=wintypes.HWND
  user.LoadImageW.argtypes=[wintypes.HINSTANCE,wintypes.LPCWSTR,wintypes.UINT,ctypes.c_int,ctypes.c_int,wintypes.UINT];user.LoadImageW.restype=wintypes.HANDLE
  user.SendMessageW.argtypes=[wintypes.HWND,wintypes.UINT,wintypes.WPARAM,wintypes.LPARAM];user.SendMessageW.restype=ctypes.c_ssize_t
  hwnd=user.GetAncestor(self.winfo_id(),2);self.native_icons=[]
  for kind,cx,cy in [(1,11,12),(0,49,50)]:
   icon=user.LoadImageW(None,resource('assets/icona.ico'),1,user.GetSystemMetrics(cx),user.GetSystemMetrics(cy),0x10)
   if icon:user.SendMessageW(hwnd,0x80,kind,icon);self.native_icons.append(icon)
 def shape_changed(self):
  for k in ('t_top','t_bottom','t_left','t_right'):self.input_widgets[k].configure(state='normal' if self.vars['tipo_sezione'].get()=='Cava' else 'disabled')
  if not self.loading:self.edited()
 def navigate(self,event,delta):
  active=[w for w in self.entries if str(w.cget('state'))!='disabled' and w.winfo_ismapped()]
  i=active.index(event.widget); nxt=active[(i+delta)%len(active)];nxt.focus_set();nxt.selection_range(0,'end');return 'break'
 def edited(self,*args):
  if self.loading:return
  if self.pending:self.after_cancel(self.pending)
  self.pending=self.after(350,lambda:self.recalc(False))
 def values(self):
  values={k:float(v.get().strip().replace(',','.')) for k,v in self.vars.items() if k!='tipo_sezione'}
  values['tipo_sezione']=self.vars['tipo_sezione'].get();return values
 def set_values(self,data):
  if self.pending:self.after_cancel(self.pending);self.pending=None
  self.loading=True
  merged=dict(DEFAULTS);merged.update(data)
  for k,var in self.vars.items():var.set(str(merged[k]).replace('.',','))
  self.shape_changed()
  self.loading=False;self.recalc(False)
 def defaults(self):self.set_values(DEFAULTS)
 def recalc(self,show=True):
  if self.pending:self.after_cancel(self.pending);self.pending=None
  try:self.res=calculate(self.values())
  except (ValueError,OverflowError) as ex:
   self.res=None
   for label in self.labels.values():label.configure(text='—')
   self.esito.svuota('Dati incompleti o non validi');self.esito_int.svuota('Dati incompleti o non validi');self.status.set('Correggere i dati: '+str(ex));self.redraw()
   if show:messagebox.showerror('Dati non validi',str(ex),parent=self)
   return False
  for key,label in self.labels.items():label.configure(text=fmt(self.res[key]))
  self.update_esito()
  self.status.set('Calcolo aggiornato — '+self.res['outcome']);self.redraw();return True
 def update_esito(self):
  """Barre di sfruttamento (stile mensole tozze): in Verifica torsione [4.1.35]-[4.1.37], ctg θ [4.1.38], spigoli; in Interazione la [4.1.40]."""
  from pannello_esito import riga
  r=self.res;v=r['input'];T=v['TEd']
  righe=[riga('Bielle compresse TRcd [4.1.35]',T,r['TRcd'],'kNm'),riga('Staffe TRsd [4.1.36]',T,r['TRsd'],'kNm'),riga('Barre longitudinali TRld [4.1.37]',T,r['TRld'],'kNm'),
   riga('Limiti 1 ≤ ctg θ ≤ 2,5 [4.1.38]',r['cot'],None,'—',ok=r['angle_ok']),
   riga('Barre longitudinali nei quattro spigoli',None,None,'—',ok=r['corners_ok'])]
  if r.get('avvisi'):righe.append(riga('Spessore pareti ≥ 2c (t = spessore minimo reale)',r['t'],r['two_c'],'mm',dec=0,stato='AVVISO'))
  self.esito.mostra(righe,ok=r['ok'])
  self.esito_int.mostra([riga('Interazione TEd/TRcd + VEd/VRcd [4.1.40]',r['interaction'],1.,'—',eta=r['interaction'])])
 def redraw(self):
  for i,c in enumerate(self.canvases):draw(c,self.res,i==1,scale=getattr(self,'scala',1.))
 def open(self):
  p=filedialog.askopenfilename(filetypes=[('Dati torsione','*.vtor')],parent=self)
  if not p:return
  try:
   self.load_data(p)
  except (OSError,ValueError,KeyError) as ex:messagebox.showerror('Apertura dati',str(ex),parent=self)
 def save(self):
  if not self.recalc():return
  p=filedialog.asksaveasfilename(defaultextension='.vtor',filetypes=[('Dati torsione','*.vtor')],parent=self)
  if p:
   try:
    self.save_data(p)
   except OSError as ex:messagebox.showerror('Salvataggio',str(ex),parent=self)
 def load_data(self,path):
  with open(path,encoding='utf-8-sig') as f:data=json.load(f)['input']
  calculate(data);self.set_values(data)
 def save_data(self,path):
  if self.res is None:raise ValueError('Calcolare dati validi prima di salvare')
  with open(path,'w',encoding='utf-8') as f:json.dump({'version':2,'input':self.res['input']},f,indent=2)
 def write_csv(self,path):
  if self.res is None:raise ValueError('Calcolare dati validi prima di esportare')
  def value(v):
   if isinstance(v,bool):return 'OK' if v else 'NON OK'
   if isinstance(v,(int,float)):return str(v).replace('.',',')
   return str(v)
  with open(path,'w',encoding='utf-8-sig',newline='') as f:
   writer=csv.writer(f,delimiter=';');writer.writerow(['Sezione','Grandezza','Valore','Unità'])
   writer.writerow(['Input','Tipo di sezione',self.res['input']['tipo_sezione'],'-'])
   for k,label,unit in FIELDS:writer.writerow(['Input',label,value(self.res['input'][k]),unit])
   for k,label,unit in DERIVED+RESISTANCES+INTERACTION:writer.writerow(['Risultati',label,value(self.res[k]),unit])
   writer.writerow(['Risultati','Esito complessivo',self.res['outcome'],'-'])
 def export_csv(self):
  if not self.recalc():return
  path=filedialog.asksaveasfilename(defaultextension='.csv',filetypes=[('Risultati CSV','*.csv')],parent=self)
  if not path:return
  try:self.write_csv(path);self.status.set('CSV salvato: '+path)
  except OSError as ex:messagebox.showerror('Esportazione CSV',str(ex),parent=self)
 def report(self):
  if not self.recalc():return
  p=filedialog.asksaveasfilename(defaultextension='.docx',filetypes=[('Relazione Word','*.docx')],parent=self)
  if not p:return
  try:
   from relazione import export_report
   export_report(p,self.res);self.status.set('Relazione salvata: '+p)
  except OSError as ex:messagebox.showerror('Relazione',str(ex),parent=self)
if __name__=='__main__':
 enable_dpi();app=App()
 if '--verify-release' in sys.argv:
  from verifica_eseguibile import verify
  try:verify(app,sys.argv[sys.argv.index('--verify-release')+1])
  finally:app.destroy()
  sys.exit(0)
 if '--smoke-test' in sys.argv:
  assert app.res and app.res['ok'];app.update();app.after(500,app.destroy)
 app.mainloop()
