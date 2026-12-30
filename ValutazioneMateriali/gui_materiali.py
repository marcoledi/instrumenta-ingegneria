import tkinter as tk,json,os,sys,csv,math
from tkinter import ttk,filedialog,messagebox,font as tkfont
from calc_engine_materiali import *
BG='#f4f6f9';HEADER='#10233a';ACCENT='#1a4d7a';GRID='#c5ccd4';AUTO='#e1e4e8';FONT='Segoe UI';AUTORE='Ing. Febbo Marco'
def rp(x):return os.path.join(getattr(sys,'_MEIPASS',os.path.dirname(os.path.abspath(__file__))),x)
def fmt(x,d=2,u=''):
 try:return f'{x:.{d}f}'.replace('.',',')+(f' {u}' if u else '')
 except:return '-'
def enable_dpi_awareness():
 # Native Windows DPI rendering avoids bitmap scaling of fonts and Canvas plots.
 if sys.platform=='win32':
  import ctypes
  try:ctypes.windll.user32.SetProcessDpiAwarenessContext(ctypes.c_void_p(-4))
  except (AttributeError,OSError):
   try:ctypes.windll.shcore.SetProcessDpiAwareness(1)
   except (AttributeError,OSError):pass

class Sheet(ttk.Frame):
 def __init__(self,p,columns,editable,changed):
  super().__init__(p)
  self.columns=columns;self.editable=set(editable);self.changed=changed
  self.active=(None,None);self.editor=None;self.cells={};self.edges={};self.selection_anchor=None
  self.t=ttk.Treeview(self,columns=[c[0] for c in columns],show='headings',selectmode='extended',style='Grid.Treeview')
  for k,label,w,auto in columns:
   self.t.heading(k,text=label);self.t.column(k,width=w,minwidth=65,anchor='center',stretch=True)
  # Treeview is only the data model. A single Canvas owns every visible pixel:
  # native focus/scroll repaint cannot erase overlapping child widgets.
  self.user_widths=None;self.resize_drag=None
  self.cellfont=tkfont.Font(family=FONT,size=10)
  self.boldfont=tkfont.Font(family=FONT,size=10,weight='bold')
  self.rowheight=self.cellfont.metrics('linespace')+6
  self.head=tk.Canvas(self,height=self.rowheight+8,bg='#dbe3ec',highlightthickness=0)
  self.canvas=tk.Canvas(self,bg='white',highlightthickness=0,yscrollincrement=self.rowheight)
  ys=ttk.Scrollbar(self,orient='vertical',command=lambda *a:self.scroll(self.canvas.yview,*a))
  xs=ttk.Scrollbar(self,orient='horizontal',command=lambda *a:self.scroll(self.canvas.xview,*a))
  self.canvas.configure(yscrollcommand=ys.set,xscrollcommand=lambda a,b:(xs.set(a,b),self.head.xview_moveto(a)))
  self.head.grid(row=0,column=0,sticky='ew');self.canvas.grid(row=1,column=0,sticky='nsew')
  ys.grid(row=1,column=1,sticky='ns');xs.grid(row=2,column=0,sticky='ew')
  self.rowconfigure(1,weight=1);self.columnconfigure(0,weight=1)
  self.head.bind('<Motion>',self.header_motion)
  self.head.bind('<Button-1>',self.resize_start)
  self.head.bind('<B1-Motion>',self.resize_move)
  self.head.bind('<ButtonRelease-1>',self.resize_end)
  self.canvas.bind('<Button-1>',self.pick);self.canvas.bind('<KeyPress>',self.typ)
  self.canvas.bind('<Return>',lambda e:self.edit());self.canvas.bind('<Delete>',self.clear)
  self.canvas.bind('<Configure>',lambda e:self.paint())
  self.canvas.bind('<MouseWheel>',self.wheel)
  self.canvas.bind('<Control-v>',self.paste);self.canvas.bind('<Control-V>',self.paste)
  self.canvas.bind('<Double-1>',lambda e:self.edit())
  for key,dr,dc in [('Left',0,-1),('Right',0,1),('Up',-1,0),('Down',1,0),('Tab',0,1)]:
   self.canvas.bind('<'+key+'>',lambda e,r=dr,c=dc:self.move(r,c))
  self.canvas.bind('<Shift-Tab>',lambda e:self.move(0,-1))
 def header_edge(self,x):
  x=self.head.canvasx(x)
  return next((i for i in range(len(self.widths)) if abs(x-self.offsets[i]-self.widths[i])<=6),None)
 def header_motion(self,e):
  self.head.configure(cursor='sb_h_double_arrow' if self.header_edge(e.x) is not None else '')
 def resize_start(self,e):
  col=self.header_edge(e.x)
  if col is not None:
   self.commit();self.user_widths=list(self.widths);self.resize_drag=(col,e.x,self.widths[col]);return 'break'
 def resize_move(self,e):
  if self.resize_drag is not None:
   col,x,width=self.resize_drag;self.user_widths[col]=max(65,width+e.x-x);self.paint();return 'break'
 def resize_end(self,e):
  self.resize_drag=None;self.header_motion(e)
 def wheel(self,e):
  self.scroll(self.canvas.yview,'scroll',-int(e.delta/120) or (-1 if e.delta>0 else 1),'units');return 'break'
 def bounds(self,row,col):
  ids=list(self.t.get_children())
  if row not in ids:return None
  return (self.offsets[col],ids.index(row)*self.rowheight,self.widths[col],self.rowheight)
 def see(self,row,col):
  self.paint();x,y,w,h=self.bounds(row,col)
  for axis,pos,size,viewport,total in [('y',y,h,self.canvas.winfo_height(),self.totalheight),('x',x,w,self.canvas.winfo_width(),self.totalwidth)]:
   view=getattr(self.canvas,axis+'view');left=view()[0]*total
   if pos<left:view('moveto',pos/total)
   elif pos+size>left+viewport:view('moveto',max(0,(pos+size-viewport)/total))

 def set(self,rows):
  self.cancel_edit();self.active=(None,None);self.selection_anchor=None;self.t.delete(*self.t.get_children())
  for i,r in enumerate(rows,1):
   self.t.insert('','end',values=[i if k=='num' else r.get(k,'') for k,_,_,_ in self.columns],tags=('row',))
  self.after_idle(self.paint)
 def records(self):return [{k:self.t.set(i,k) for k,_,_,_ in self.columns} for i in self.t.get_children()]
 def pick(self,e):
  x=self.canvas.canvasx(e.x);y=self.canvas.canvasy(e.y);ids=self.t.get_children();ri=int(y//self.rowheight)
  if 0<=ri<len(ids):
   for ci,left in enumerate(self.offsets):
    if left<=x<left+self.widths[ci]:self.select_cell(ids[ri],ci,e.state);break
 def typ(self,e):
  if e.state & 4:return
  r,c=self.active
  if not r:return
  if e.char and e.char.isprintable():
   if self.columns[c][0]=='Elemento' or e.char.isdigit() or e.char in '.,-+':
    self.edit(e.char);return 'break'
 def edit(self,start=None):
  r,c=self.active
  if not r or self.columns[c][0] not in self.editable:return 'break'
  self.commit();self.see(r,c);b=self.bounds(r,c)
  if not b:return 'break'
  self.editor_cell=(r,c)
  self.editor=tk.Entry(self.canvas,justify='left' if self.columns[c][0]=='Elemento' else 'center',font=(FONT,10),bg='#dbeaf7',fg=HEADER,selectbackground='#c9def2',selectforeground=HEADER,relief='flat',bd=0,highlightthickness=1,highlightbackground=ACCENT,highlightcolor=ACCENT)
  self.editor.insert(0,start if start is not None else self.t.set(r,self.columns[c][0]))
  self.editor.place(x=b[0]-self.canvas.canvasx(0),y=b[1]-self.canvas.canvasy(0),width=b[2],height=b[3]);self.editor.focus_set()
  if start is None:self.editor.select_range(0,'end')
  self.editor.bind('<Return>',lambda e:self.finish_edit())
  self.editor.bind('<FocusOut>',lambda e:self.commit())
  self.editor.bind('<Escape>',lambda e:self.cancel_edit())
  self.editor.bind('<MouseWheel>',self.wheel)
  for key,dr,dc in [('Left',0,-1),('Right',0,1),('Up',-1,0),('Down',1,0),('Tab',0,1)]:
   self.editor.bind('<'+key+'>',lambda e,r=dr,c=dc:self.move(r,c))
  self.editor.bind('<Shift-Tab>',lambda e:self.move(0,-1))
  # Ctrl+left/right retain normal text cursor movement for names.
  self.editor.bind('<Control-Left>',lambda e:None);self.editor.bind('<Control-Right>',lambda e:None)
  self.editor.bind('<Control-v>',self.paste);self.editor.bind('<Control-V>',self.paste)
  return 'break'
 def commit(self):
  if self.editor is None:return
  editor=self.editor;self.editor=None;r,c=self.editor_cell;value=editor.get();editor.destroy()
  if self.t.exists(r):self.t.set(r,self.columns[c][0],value);self.changed()
  self.paint()
 def finish_edit(self):self.commit();self.canvas.focus_set();return 'break'
 def cancel_edit(self):
  if self.editor is not None:
   editor=self.editor;self.editor=None;editor.destroy()
  self.canvas.focus_set();return 'break'
 def move(self,dr,dc):
  self.commit();ids=list(self.t.get_children());cols=[i for i,c in enumerate(self.columns) if c[0] in self.editable]
  if not ids or not cols:return 'break'
  r,c=self.active
  if r not in ids:r=ids[0]
  if c not in cols:c=cols[0]
  ri=ids.index(r);ci=cols.index(c)
  if dc:
   ci+=dc
   if ci>=len(cols):ci=0;ri=min(len(ids)-1,ri+1)
   elif ci<0:ci=len(cols)-1;ri=max(0,ri-1)
  ri=max(0,min(len(ids)-1,ri+dr))
  self.select_cell(ids[ri],cols[ci]);self.see(ids[ri],cols[ci])
  return 'break'
 def scroll(self,command,*args):self.commit();command(*args);self.paint()
 def paste(self,e=None):
  r,c=self.active
  if not r or self.columns[c][0] not in self.editable:return 'break'
  try:lines=self.clipboard_get().replace('\r','').splitlines()
  except tk.TclError:return 'break'
  self.cancel_edit();ids=list(self.t.get_children());first=ids.index(r)
  keys=[k for k,_,_,_ in self.columns if k in self.editable];start=keys.index(self.columns[c][0])
  for offset,line in enumerate(lines):
   while first+offset>=len(ids):ids.append(self.t.insert('','end',values=['']*len(self.columns),tags=('row',)))
   for key,value in zip(keys[start:],line.split('\t')):self.t.set(ids[first+offset],key,value.strip())
  self.renumber();self.changed();self.paint();return 'break'
 def clear(self,e=None):
  r,c=self.active
  if r and self.columns[c][0] in self.editable:self.t.set(r,self.columns[c][0],'');self.changed();self.paint()
  return 'break'
 def add(self):
  self.commit();r=self.t.insert('','end',values=['']*len(self.columns),tags=('row',));self.renumber();self.changed();self.select_cell(r,next(i for i,c in enumerate(self.columns) if c[0] in self.editable));self.see(*self.active)
 def delete(self):
  self.commit()
  for r in self.t.selection():self.t.delete(r)
  self.active=(None,None);self.renumber();self.changed();self.paint()
 def renumber(self):
  for i,r in enumerate(self.t.get_children(),1):self.t.set(r,'num',i)
 def paint(self):
  if not self.winfo_exists():return
  ids=self.t.get_children();self.widths=list(self.user_widths) if self.user_widths else [round(c[2]*getattr(self,'display_scale',1.)) for c in self.columns]
  if self.user_widths is None:self.widths[1]+=max(0,self.canvas.winfo_width()-sum(self.widths))
  self.offsets=[];x=0
  for w in self.widths:self.offsets.append(x);x+=w
  self.totalwidth=max(1,x);self.totalheight=max(1,len(ids)*self.rowheight)
  self.canvas.configure(scrollregion=(0,0,self.totalwidth,self.totalheight))
  self.head.configure(scrollregion=(0,0,self.totalwidth,self.rowheight+8));self.head.delete('all')
  for ci,(k,label,w,auto) in enumerate(self.columns):
   x=self.offsets[ci];w=self.widths[ci]
   full_label=label
   while label and self.boldfont.measure(label)>w-12:label=label[:-1]
   if label!=full_label:label=label[:-1]+'…'
   self.head.create_text(x+w/2,(self.rowheight+8)/2,text=label,font=self.boldfont,fill=HEADER)
   self.head.create_line(x,0,x,self.rowheight+8,fill=GRID,width=1)
  present=set()
  for ri,r in enumerate(ids):
   y=ri*self.rowheight
   for ci,(k,label,w,auto) in enumerate(self.columns):
    key=(r,ci);present.add(key);x=self.offsets[ci];w=self.widths[ci];number=k=='num'
    if key not in self.cells:
     self.cells[key]=(self.canvas.create_rectangle(0,0,0,0,outline=''),self.canvas.create_text(0,0))
    rect,text=self.cells[key];selected=self.active==key
    self.canvas.coords(rect,x,y,x+w,y+self.rowheight)
    self.canvas.itemconfigure(rect,fill='#dbeaf7' if r in self.t.selection() else '#e8edf2' if number else AUTO if auto else 'white')
    value=self.t.set(r,k);font=self.boldfont if number else self.cellfont
    while value and font.measure(value)>w-12:value=value[:-1]
    if value!=self.t.set(r,k):value=value[:-1]+'…'
    self.canvas.coords(text,x+6 if k=='Elemento' else x+w/2,y+self.rowheight/2)
    self.canvas.itemconfigure(text,text=value,font=font,fill=HEADER if auto or number else ACCENT,anchor='w' if k=='Elemento' else 'center')
  for key in list(self.cells):
   if key not in present:
    for item in self.cells.pop(key):self.canvas.delete(item)
  self.canvas.delete('grid')
  for x in self.offsets+[self.totalwidth-1]:self.canvas.create_line(x,0,x,self.totalheight,fill=GRID,width=1,tags='grid')
  for ri in range(len(ids)+1):self.canvas.create_line(0,ri*self.rowheight,self.totalwidth,ri*self.rowheight,fill=GRID,width=1,tags='grid')
  self.canvas.delete('active')
  if self.active in present:
   x,y,w,h=self.bounds(*self.active);self.canvas.create_rectangle(x+1,y+1,x+w-1,y+h-1,outline=ACCENT,width=1,tags='active')
  if self.editor:self.editor.lift()
 def select_cell(self,row,col,state=0):
  self.commit();self.active=(row,col)
  if state & 4:
   if row in self.t.selection():self.t.selection_remove(row)
   else:self.t.selection_add(row)
  elif state & 1:
   ids=list(self.t.get_children());anchor=self.selection_anchor
   if anchor in ids:
    a,b=sorted((ids.index(anchor),ids.index(row)));self.t.selection_set(ids[a:b+1])
   else:self.t.selection_set(row)
  else:self.t.selection_set(row)
  if not state & 1:self.selection_anchor=row
  self.t.focus(row);self.canvas.focus_set();self.paint()
class App(tk.Tk):
 def __init__(self):
  enable_dpi_awareness()
  super().__init__();self.title('Valutazione resistenze materiali - '+AUTORE);self.geometry(f'{min(1520,self.winfo_screenwidth()-60)}x{min(920,self.winfo_screenheight()-100)}');self.style();self.data=json.load(open(rp('dati_esempio.json')));self.build();self.load();self.update_idletasks();from adattamento_monitor import AdattamentoMonitor;self.monitor_adapter=AdattamentoMonitor(self)
 def style(self):
  s=ttk.Style(self);s.theme_use('clam');s.configure('.',font=(FONT,10),background=BG);s.configure('TFrame',background=BG);s.configure('TLabel',background=BG);s.configure('TLabelframe',background=BG);s.configure('TLabelframe.Label',background=BG,foreground=ACCENT,font=(FONT,10,'bold'));s.configure('Grid.Treeview',font=(FONT,10),rowheight=tkfont.Font(family=FONT,size=10).metrics('linespace')+6,background='white',fieldbackground='white',borderwidth=1,relief='solid');s.configure('Grid.Treeview.Heading',font=(FONT,10,'bold'),background='#dbe3ec',foreground=HEADER,borderwidth=1,relief='solid')
 def menu(self):
  self.project_path=None
  bar=tk.Menu(self)
  f=tk.Menu(bar,tearoff=0);f.add_command(label='Apri dati…',command=self.open_data,accelerator='Ctrl+O');f.add_command(label='Salva dati',command=self.save_data,accelerator='Ctrl+S');f.add_command(label='Salva dati con nome…',command=lambda:self.save_data(True));f.add_separator();f.add_command(label='Esporta risultati CSV…',command=self.export_csv);f.add_command(label='Relazione di calcolo Word…',command=self.export_report);f.add_separator();f.add_command(label='Esci',command=self.destroy);bar.add_cascade(label='File',menu=f)
  c=tk.Menu(bar,tearoff=0);c.add_command(label='Calcola',command=self.calculate,accelerator='F5');c.add_command(label='Ripristina dati esempio',command=self.reset_data);bar.add_cascade(label='Calcolo',menu=c)
  h=tk.Menu(bar,tearoff=0);h.add_command(label='Informazioni',command=lambda:messagebox.showinfo('Informazioni','Valutazione materiali v10\n'+AUTORE+'\nDistribuzioni lognormali fy e ft.\nIncolla da Excel: seleziona una cella input e premi Ctrl+V.'));bar.add_cascade(label='?',menu=h);self.config(menu=bar)
  self.bind('<Control-o>',lambda e:self.open_data());self.bind('<Control-s>',lambda e:self.save_data());self.bind('<F5>',lambda e:self.calculate())
 def snapshot(self):
  return dict(versione=9,cls=self.carote.records(),cls_cubi=self.cubi.records(),acciaio=self.sg.records(),relazione=getattr(self,'report_meta',{}),parametri=dict(tipo_cls=self.ctipo.get(),clv=self.clv.get(),cfn=self.cfn.get(),slv=self.slv.get(),sfn=self.sfn.get()))
 def open_data(self):
  path=filedialog.askopenfilename(filetypes=[('Dati JSON','*.json')])
  if not path:return
  try:
   with open(path,encoding='utf-8') as f:data=json.load(f)
   if not all(isinstance(data.get(k),list) and all(isinstance(r,dict) for r in data[k]) for k in ('cls','acciaio')):raise ValueError('Formato dati non valido')
   self.data=data;self.load();self.project_path=path
  except Exception as e:messagebox.showerror('Apertura dati',str(e))
 def save_data(self,as_new=False):
  self.commit_sheets()
  self.focus_set();self.update_idletasks()
  path=self.project_path if not as_new else None
  path=path or filedialog.asksaveasfilename(defaultextension='.json',filetypes=[('Dati JSON','*.json')])
  if path:
   try:
    with open(path,'w',encoding='utf-8') as f:json.dump(self.snapshot(),f,ensure_ascii=False,indent=2)
    self.project_path=path;self.status.set('Dati salvati')
   except OSError as e:messagebox.showerror('Salvataggio',str(e))
 def export_csv(self):
  self.commit_sheets()
  self.focus_set();self.update_idletasks();self.recalc()
  path=filedialog.asksaveasfilename(defaultextension='.csv',filetypes=[('CSV','*.csv')])
  if path:
   try:
    with open(path,'w',newline='',encoding='utf-8-sig') as f:
     writer=csv.writer(f,delimiter=';')
     for title,g in [('Calcestruzzo — carote',self.carote),('Calcestruzzo — cubi da getto',self.cubi),('Acciaio',self.sg)]:
      writer.writerow([title]);writer.writerow([c[1] for c in g.columns]);writer.writerows([[r[k] for k,_,_,_ in g.columns] for r in g.records()]);writer.writerow([])
   except OSError as e:messagebox.showerror('Esportazione',str(e))
 def export_report(self):
  self.commit_sheets();self.recalc()
  path=filedialog.asksaveasfilename(parent=self,defaultextension='.docx',initialfile='Relazione_valutazione_materiali.docx',filetypes=[('Relazione Word','*.docx')])
  if not path:return
  try:
   self.write_report(path);self.status.set('Relazione Word salvata')
   messagebox.showinfo('Relazione di calcolo','Relazione salvata in:\n'+path,parent=self)
  except Exception as e:messagebox.showerror('Relazione di calcolo',str(e),parent=self)
 def write_report(self,path):
  from relazione_materiali import esporta_relazione
  self.commit_sheets();self.recalc()
  esporta_relazione(path,self.snapshot(),self.cr,self.sr,logo=rp('assets/icona.png'),autore=AUTORE)
 def calculate(self):
  self.commit_sheets();self.recalc()
 def reset_data(self):
  if messagebox.askyesno('Ripristino','Sostituire i dati correnti con quelli di esempio?'):
   with open(rp('dati_esempio.json'),encoding='utf-8') as f:self.data=json.load(f)
   self.load();self.project_path=None
 def build(self):
  self.menu()
  hd=tk.Frame(self,bg=HEADER,padx=14,pady=8);hd.pack(fill='x');self.logo=tk.PhotoImage(file=rp('assets/logo32.png'));self.iconphoto(True,self.logo);tk.Label(hd,image=self.logo,bg=HEADER,bd=0).pack(side='left',padx=(0,10));tk.Label(hd,text='Valutazione resistenze caratteristiche dei materiali',bg=HEADER,fg='white',font=(FONT+' Semibold',13)).pack(side='left');tk.Label(hd,text='  |  '+AUTORE,bg=HEADER,fg='#c8d8ea',font=(FONT,10,'italic')).pack(side='left')
  self.nb=ttk.Notebook(self);self.nb.pack(fill='both',expand=True,padx=7,pady=7);self.page_cls();self.page_st();self.status=tk.StringVar(value='Pronto');ttk.Label(self,textvariable=self.status,relief='sunken').pack(fill='x')
 def left(self,page,steel=False):
  p=ttk.Frame(page,width=285);p.pack(side='left',fill='y');b=ttk.Labelframe(p,text='Parametri in ingresso',padding=8);b.pack(fill='x',padx=5,pady=5);lv=tk.StringVar(value='LC3');fn=tk.StringVar(value='UNITARIO' if steel else 'OPERATIVITA');fc=tk.StringVar();gm=tk.StringVar()
  for i,(lab,var,vals) in enumerate([('Livello conoscenza',lv,list(FC_MAP)),('Finalita verifica',fn,list(GAMMA_S if steel else GAMMA_C))]):ttk.Label(b,text=lab).grid(row=i,column=0,sticky='w');q=ttk.Combobox(b,textvariable=var,values=vals,state='readonly',width=16);q.grid(row=i,column=1,pady=2);q.bind('<<ComboboxSelected>>',lambda e:self.recalc())
  ttk.Label(b,text='FC').grid(row=2,column=0,sticky='w');ttk.Label(b,textvariable=fc,foreground=ACCENT).grid(row=2,column=1);ttk.Label(b,text='gamma_s' if steel else 'gamma_c').grid(row=3,column=0,sticky='w');ttk.Label(b,textvariable=gm,foreground=ACCENT).grid(row=3,column=1);return p,lv,fn,fc,gm
 def stats(self,p,title,steel=False):
  b=ttk.Labelframe(p,text=title,padding=7);b.pack(fill='x',padx=5,pady=5);out={};labels=[('n','n','-'),('mean','f_m','MPa'),('min','f_min','MPa'),('sd','s','MPa'),('fk','f_k,5%','MPa'),('cov','C.O.V.','%'),('ramo','f_m/(FC gamma)','MPa'),('fd','f_d','MPa')]
  for i,(k,sym,u) in enumerate(labels):ttk.Label(b,text=sym).grid(row=i,column=0,sticky='w');v=ttk.Label(b,text='-',width=17,anchor='e',foreground=ACCENT);v.grid(row=i,column=1);out[k]=(v,u)
  return out
 def tools(self,r,g):
  b=ttk.Frame(r);b.pack(fill='x',pady=3);ttk.Button(b,text='Aggiungi riga',command=g.add).pack(side='left',padx=3);ttk.Button(b,text='Elimina righe selezionate',command=g.delete).pack(side='left');ttk.Button(b,text='Relazione di calcolo Word…',command=self.export_report).pack(side='left',padx=(8,0))
 def commit_sheets(self):
  for g in (self.carote,self.cubi,self.sg):g.commit()
 def switch_cls(self,e=None):
  self.cg.commit()
  self.carote.pack_forget();self.cubi.pack_forget()
  cube=self.ctipo.get()=='Cubi da getto';self.cg=self.cubi if cube else self.carote
  self.cg.pack(fill='both',expand=True)
  self.clab_frame.config(text='Statistiche cubiche Rc' if cube else 'Statistiche calcestruzzo')
  for k,text in [('mean','R_m' if cube else 'f_m'),('min','R_min' if cube else 'f_min'),('fk','R_k,5%' if cube else 'f_k,5%'),('ramo','R_m/(FC gamma)' if cube else 'f_m/(FC gamma)'),('fd','R_d LG' if cube else 'f_d')]:self.cls_symbols[k].config(text=text)
  if cube:self.eqframe.pack(fill='x',padx=5,pady=5)
  else:self.eqframe.pack_forget()
  self.recalc()
 def page_cls(self):
  p=ttk.Frame(self.nb);self.nb.add(p,text='Calcestruzzo');l,self.clv,self.cfn,self.cFC,self.cG=self.left(p)
  b=ttk.Labelframe(l,text='Tipo di provino',padding=8);b.pack(fill='x',padx=5,pady=5)
  self.ctipo=tk.StringVar(value='Carote');self.tipo_combo=ttk.Combobox(b,textvariable=self.ctipo,values=['Carote','Cubi da getto'],state='readonly',width=27);self.tipo_combo.pack(fill='x');self.tipo_combo.bind('<<ComboboxSelected>>',self.switch_cls)
  self.clab=self.stats(l,'Statistiche calcestruzzo');self.clab_frame=l.winfo_children()[-1]
  children=self.clab_frame.winfo_children();keys=['n','mean','min','sd','fk','cov','ramo','fd'];self.cls_symbols={k:children[i*2] for i,k in enumerate(keys)}
  self.eqframe=ttk.Labelframe(l,text='Equivalenti cilindriche (0,83 Rc)',padding=7);self.eq_labels={}
  for i,(k,lab) in enumerate([('mean','f_m,eq'),('fk','f_k,eq'),('fd','f_d,eq LG')]):
   ttk.Label(self.eqframe,text=lab).grid(row=i,column=0,sticky='w');v=ttk.Label(self.eqframe,text='-',width=18,anchor='e',foreground=ACCENT);v.grid(row=i,column=1);self.eq_labels[k]=(v,'MPa')
  self.cn_info=tk.StringVar();ttk.Label(l,textvariable=self.cn_info,wraplength=280,foreground=ACCENT).pack(fill='x',padx=7,pady=4)
  r=ttk.Frame(p);r.pack(side='left',fill='both',expand=True)
  tools=ttk.Frame(r);tools.pack(fill='x',pady=3)
  ttk.Button(tools,text='Aggiungi riga',command=lambda:self.cg.add()).pack(side='left',padx=3)
  ttk.Button(tools,text='Elimina righe selezionate',command=lambda:self.cg.delete()).pack(side='left')
  ttk.Button(tools,text='Relazione di calcolo Word…',command=self.export_report).pack(side='left',padx=(8,0))
  holder=ttk.Frame(r);holder.pack(fill='both',expand=True)
  cols=[('num','N. provino',105,True),('Elemento','Elemento',220,False),('D','D [mm]',85,False),('h','h provino [mm]',105,False),('fc','fc, prova [MPa]',115,False),('Fd_LG','Fd_LG [-]',95,True),('Rc_fc_is_MPa','Rc/fc,is [MPa]',125,True),('ln_Rc_fc_is','ln(Rc/fc,is)',110,True)]
  self.carote=Sheet(holder,cols,{'Elemento','D','h','fc'},self.recalc)
  cols=[('num','N. provino',105,True),('Elemento','Elemento',220,False),('L','L [mm]',85,False),('Rc','Rc, prova [MPa]',155,False),('fc_eq','fc,eq [MPa]',125,True),('ln_Rc_fc_is','ln(Rc)',110,True)]
  self.cubi=Sheet(holder,cols,{'Elemento','L','Rc'},self.recalc);self.cg=self.carote;self.cg.pack(fill='both',expand=True);self.cc=self.charts(r)
 def page_st(self):
  p=ttk.Frame(self.nb);self.nb.add(p,text='Acciaio');l,self.slv,self.sfn,self.sFC,self.sG=self.left(p,True);self.fyl=self.stats(l,'Statistiche fy');self.ftl=self.stats(l,'Statistiche ft');r=ttk.Frame(p);r.pack(side='left',fill='both',expand=True);cols=[('num','N. provino',105,True),('Elemento','Elemento',220,False),('fy','fy [MPa]',95,False),('ft','ft [MPa]',95,False),('ln_fy','ln_fy',95,True),('fy_valido','fy_valido [MPa]',115,True),('ft_valido','ft_valido [MPa]',115,True),('ln_ft','ln_ft',95,True)];self.sg=Sheet(r,cols,{'Elemento','fy','ft'},self.recalc);self.tools(r,self.sg);self.sg.pack(fill='both',expand=True);self.sc=self.charts(r)
 def charts(self,r):
  q=ttk.Frame(r);q.pack(fill='both',expand=True,pady=4);a=tk.Canvas(q,bg='white',highlightthickness=1,highlightbackground=GRID);b=tk.Canvas(q,bg='white',highlightthickness=1,highlightbackground=GRID);a.pack(side='left',fill='both',expand=True,padx=(0,2));b.pack(side='left',fill='both',expand=True,padx=(2,0));a.bind('<Configure>',lambda e:self.draw());b.bind('<Configure>',lambda e:self.draw());return a,b
 def nums(self,g,keys):
  o=[];g.valid_ids=[];g.invalid_count=0
  for iid,r in zip(g.t.get_children(),g.records()):
   try:
    values={k:float(str(r[k]).replace(',','.')) for k in keys}
    if not all(math.isfinite(v) and v>0 for v in values.values()):raise ValueError()
    o.append(values);g.valid_ids.append(iid)
   except (ValueError,TypeError):
    if any(str(r[k]).strip() for k in keys):g.invalid_count+=1
  return o
 def load(self):
  self.report_meta=self.data.get('relazione',{})
  self.carote.set(self.data['cls']);self.cubi.set(self.data.get('cls_cubi',[]));self.sg.set([{'num':i+1,**r} for i,r in enumerate(self.data['acciaio'])]);
  for key,var in [('clv',self.clv),('cfn',self.cfn),('slv',self.slv),('sfn',self.sfn)]:
   value=self.data.get('parametri',{}).get(key)
   allowed=FC_MAP if key.endswith('lv') else GAMMA_C if key=='cfn' else GAMMA_S
   if value in allowed:var.set(value)
  tipo=self.data.get('parametri',{}).get('tipo_cls','Carote')
  self.ctipo.set(tipo if tipo in ('Carote','Cubi da getto') else 'Carote');self.switch_cls()
 def fill(self,g,rows):
  for iid in g.t.get_children():
   for k,_,_,_ in g.columns:
    if k not in g.editable and k!='num':g.t.set(iid,k,'')
  for iid,r in zip(g.valid_ids,rows):
   for k,v in r.items():
    if k not in g.editable and k in [col[0] for col in g.columns]:g.t.set(iid,k,fmt(v,5 if k.startswith('ln') else 3))
  g.renumber();g.after_idle(g.paint)
 def lab(self,s,d):
  # MAT-03/05: n intero; con n < 2 dispersione e frattile non definiti ('-' come nella relazione)
  for k,(v,u) in d.items():x=None if (s.get('n',0) or 0)<2 and k in ('sd','cov','fk','fd') else s.get(k);v.config(text=(str(int(x)) if k=='n' and x is not None else fmt((x*100 if k=='cov' and x is not None else x),2,u)))
 def recalc(self):
  try:
   self.cr_carote=cls(self.nums(self.carote,['D','h','fc']),self.clv.get(),self.cfn.get());self.cr_cubi=cls(self.nums(self.cubi,['L','Rc']),self.clv.get(),self.cfn.get(),'Cubi da getto');self.cr=self.cr_cubi if self.ctipo.get()=='Cubi da getto' else self.cr_carote;self.sr=steel(self.nums(self.sg,['fy','ft']),self.slv.get(),self.sfn.get());self.fill(self.carote,self.cr_carote['rows']);self.fill(self.cubi,self.cr_cubi['rows']);self.fill(self.sg,self.sr['rows']);self.lab(self.cr,self.clab);self.lab(self.sr['fy'],self.fyl);self.lab(self.sr['ft'],self.ftl);self.cFC.set(fmt(FC_MAP[self.clv.get()]));self.cG.set(fmt(GAMMA_C[self.cfn.get()]));self.sFC.set(fmt(FC_MAP[self.slv.get()]));self.sG.set(fmt(GAMMA_S[self.sfn.get()]));self.lab(self.cr.get('equivalente_cilindrico',{}),self.eq_labels);self.cn_info.set('\n'.join(self.cr.get('warnings',[])));self.status.set('Calcolo aggiornato'+(' — n < 2: stima caratteristica non disponibile' if self.cr.get('n')==1 or self.sr['fy'].get('n')==1 else '')+(f' — {self.cg.invalid_count+self.sg.invalid_count} righe incomplete/non valide escluse' if self.cg.invalid_count+self.sg.invalid_count else ''));self.draw()
  except Exception as e:self.status.set(str(e))
 def axes(self,c,title,xlab,ylab,xmax,ymax,xticks=None):
  c.delete('all');w=max(c.winfo_width(),200);h=max(c.winfo_height(),180)
  scale=getattr(self,'ui_scale',1.)
  L,R,T,B=[int(v*scale) for v in (66,20,56,46)]
  c.create_text(w/2,16*scale,text=title,font=(self.ui_font((FONT,10,'bold')) if hasattr(self,'ui_font') else (FONT,10,'bold')))
  c.create_line(L,h-B,w-R,h-B,fill=HEADER);c.create_line(L,h-B,L,T,fill=HEADER)
  ticks=xticks if xticks is not None else [(i*xmax/10,i*xmax/10) for i in range(11)]
  for value,label in ticks:
   x=L+value/xmax*(w-L-R);c.create_line(x,h-B-3,x,h-B+3,fill=HEADER)
   c.create_text(x,h-B+12*scale,text=str(label) if isinstance(label,str) else fmt(label,1 if xmax<10 else 0),font=(self.ui_font((FONT,9)) if hasattr(self,'ui_font') else (FONT,9)))
  for i in range(11):
   y=h-B-i*(h-T-B)/10;value=i*ymax/10
   c.create_line(L,y,w-R,y,fill='#e5e9ed',width=1)
   c.create_line(L-3,y,L+3,y,fill=HEADER)
   label=(f'{value:.2g}'.replace('.',',') if ymax<1 else fmt(value,1))
   c.create_text(L-8,y,text=label,anchor='e',font=(self.ui_font((FONT,9)) if hasattr(self,'ui_font') else (FONT,9)))
  c.create_text((L+w-R)/2,h-9*scale,text=xlab,font=(self.ui_font((FONT,9)) if hasattr(self,'ui_font') else (FONT,9)))
  c.create_text(11*scale,(T+h-B)/2,text=ylab,angle=90,font=(self.ui_font((FONT,9)) if hasattr(self,'ui_font') else (FONT,9)))
  return w,h,L,R,T,B
 def bars(self,c,vals,fk,title,other=None,other_fk=0):
  if not vals:c.delete('all');return
  other=other or [];ym=max(vals+other+[v for v in (fk,other_fk) if v is not None])*1.12
  step_tick=max(1,math.ceil(len(vals)/10));ticks=[(i+.5,str(i+1)) for i in range(0,len(vals),step_tick)];w,h,L,R,T,B=self.axes(c,title,'Numero provino','Resistenza [MPa]',max(1,len(vals)),ym,ticks);pw=w-L-R;step=pw/len(vals)
  for values,color,part in [(vals,ACCENT,0)]+([(other,'#bc6735',1)] if other else []):
   for i,v in enumerate(values):
    x1=L+i*step+1+part*step/2;x2=L+(i+1)*step-1 if not other else L+i*step+(part+1)*step/2-1
    c.create_rectangle(x1,h-B-v/ym*(h-T-B),x2,h-B,fill=color,outline=color)
  for value,color in [(fk,ACCENT if other else '#c43b32')]+([(other_fk,'#bc6735')] if other else []):
   if value is None:continue
   y=h-B-value/ym*(h-T-B);c.create_line(L,y,w-R,y,fill=color,width=2,dash=(5,3))
  c.create_text(L+8,T-16,text='fy: blu | ft: arancio | tratteggi: f_k,5%' if other else 'Prove: blu | f_k,5%: rosso tratteggiato',anchor='w',font=(self.ui_font((FONT,8)) if hasattr(self,'ui_font') else (FONT,8)),width=w-L-R-12)
 def pdf(self,c,s,title,other=None):
  series=[(s,ACCENT)]+([(other,'#bc6735')] if other else [])
  series=[(d,color) for d,color in series if d.get('n',0)>=2]
  if not series:c.delete('all');return
  hi=max(d['mean']+3.5*d['sd'] for d,_ in series);hi=max(hi,1)
  xs=[hi*i/800 for i in range(801)]
  curves=[(d,color,[logpdf(x,d['mu_ln'],d['sd_ln']) for x in xs]) for d,color in series]
  normals=[(d,color,[math.exp(-.5*((x-d['mean'])/d['sd'])**2)/(d['sd']*math.sqrt(2*math.pi)) for x in xs]) for d,color in series if d['sd']>0]
  ym=max([max(y) for _,_,y in curves+normals]+[.001])*1.1
  w,h,L,R,T,B=self.axes(c,title,'Resistenza [MPa]','Densita',hi,ym)
  for d,color,ys in curves:
   if d['sd_ln']==0:
    x=L+d['mean']/hi*(w-L-R);c.create_line(x,T,x,h-B,fill=color,width=2,dash=(3,3));continue
   pts=[]
   for x,y in zip(xs,ys):pts.extend([L+x/hi*(w-L-R),h-B-y/ym*(h-T-B)])
   c.create_line(*pts,fill=color,width=2,smooth=True)
  for d,color,ys in normals:
   pts=[]
   for x,y in zip(xs,ys):pts.extend([L+x/hi*(w-L-R),h-B-y/ym*(h-T-B)])
   c.create_line(*pts,fill=color,width=2,dash=(4,3))
  c.create_text(L+8,T-16,text='fy blu | ft arancio · lognormale — / gaussiana - -' if other else 'Lognormale — / gaussiana - -',anchor='w',font=(self.ui_font((FONT,8)) if hasattr(self,'ui_font') else (FONT,8)),width=w-L-R-12)
 def draw(self):
  if hasattr(self,'cr'):self.bars(self.cc[0],[r['Rc_fc_is_MPa'] for r in self.cr['rows']],self.cr.get('fk',0),'Cubi da getto — Rc' if self.ctipo.get()=='Cubi da getto' else 'Carote — Rc/fc,is');self.pdf(self.cc[1],self.cr,'Distribuzione Rc' if self.ctipo.get()=='Cubi da getto' else 'Distribuzione lognormale')
  if hasattr(self,'sr'):self.bars(self.sc[0],[r['fy'] for r in self.sr['rows']],self.sr['fy'].get('fk',0),'Acciaio fy e ft',[r['ft'] for r in self.sr['rows']],self.sr['ft'].get('fk',0));self.pdf(self.sc[1],self.sr['fy'],'Distribuzioni fy e ft',self.sr['ft'])
if __name__=='__main__':
 app=App()
 if '--smoke-test' in sys.argv:
  assert app.cr['n']>0
  app.ctipo.set('Cubi da getto');app.switch_cls();assert app.cr['tipo']=='Cubi da getto'
  app.after(600,app.destroy)
 app.mainloop()

