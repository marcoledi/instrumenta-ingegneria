"""Interfaccia coerente con VerificaPunzonamento v1.3, Tkinter standalone."""
from standard_comune import FixedInputPane,standardizza
import tkinter as tk
from tkinter import ttk,font as tkfont,filedialog,messagebox
import ctypes,sys,json,csv
from pathlib import Path
from calc_engine import BASE,MODEL,TYPES,DEFAULT,calculate,fmt
import schema
BG='#f4f6f9';HEADER='#10233a';BLUE='#1a4d7a';OK='#0a7a2a';NO='#b30000'
def high_dpi():
    if sys.platform=='win32':
        try:ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID('Marco.DettagliCostruttivi.1')
        except Exception:pass
        try:ctypes.windll.user32.SetProcessDpiAwarenessContext(ctypes.c_void_p(-4))
        except Exception:
            try:ctypes.windll.shcore.SetProcessDpiAwareness(1)
            except Exception:pass
class ScrollFrame(ttk.Frame):
    def __init__(self,parent):
        super().__init__(parent);self.canvas=tk.Canvas(self,bg=BG,highlightthickness=0);self.scroll=ttk.Scrollbar(self,orient='vertical',command=self.canvas.yview);self.scroll.pack(side='right',fill='y');self.canvas.pack(fill='both',expand=True);self.canvas.configure(yscrollcommand=self.scroll.set);self.inner=ttk.Frame(self.canvas);self.item=self.canvas.create_window(0,0,anchor='nw',window=self.inner);self.inner.bind('<Configure>',lambda e:self.canvas.configure(scrollregion=self.canvas.bbox('all')));self.canvas.bind('<Configure>',lambda e:self.canvas.itemconfigure(self.item,width=e.width))
class App:
    def __init__(self,root):
        self.root=root;self.scale=1;self.pending=None;self.loading=True;self.result=None;self.signature=None;self.monitor=None;self.current='Travi';self.file=None;self.zoom={'section':1,'long':1,'side':1};self.widgets={};self.holders={};self.labels={};self.groups={};self.field_rows={};self.table_rows={};self.tooltips={}
        root.title('Verifica dettagli costruttivi in c.a. — v1.0');root.geometry('1440x900');root.minsize(800,540);root.configure(bg=BG)
        try:root.iconbitmap(str(BASE/'assets/icona.ico'))
        except tk.TclError:pass
        self.fonts={k:tkfont.Font(family='Segoe UI Semibold' if k=='title' else 'Segoe UI',size=-size,weight=weight) for k,size,weight in [('body',13,'normal'),('bold',13,'bold'),('title',16,'normal'),('small',12,'normal'),('big',16,'bold')]}
        root.option_add('*Font',self.fonts['body']);self.style=ttk.Style();self.style.theme_use('clam');self.style.configure('.',background=BG,font=self.fonts['body']);self.style.configure('TLabelframe',background=BG,bordercolor='#a9b0b9');self.style.configure('TLabelframe.Label',foreground=BLUE,font=self.fonts['bold']);self.style.configure('Section.TLabel',foreground=BLUE,font=self.fonts['bold']);self.style.configure('Toolbar.TButton',padding=(10,5));self.style.configure('TNotebook.Tab',padding=(12,7));self.style.configure('Treeview',font=self.fonts['body'],rowheight=27,background='white',fieldbackground='white');self.style.configure('Treeview.Heading',font=self.fonts['bold']);self.style.map('Treeview',background=[('selected','#d4e6f7')],foreground=[('selected','#10233a')])
        head=tk.Frame(root,bg=HEADER);head.pack(fill='x');self.logo_label=tk.Label(head,bg=HEADER);self.logo_label.pack(side='left',padx=(12,10),pady=4);tk.Label(head,text='Verifica dettagli costruttivi in c.a.',font=self.fonts['title'],bg=HEADER,fg='white').pack(side='left');tk.Label(head,text='   |   Ing. Marco Febbo',font=self.fonts['body'],bg=HEADER,fg='#c8d8ea').pack(side='left')
        toolbar=ttk.Frame(root,padding=(10,8));toolbar.pack(fill='x')
        for title,cmd in [('Calcola',self.recalc),('Apri dati…',self.load),('Salva dati',self.save),('Esporta CSV',self.export),('Relazione Word',self.report)]:ttk.Button(toolbar,text=title,style='Toolbar.TButton',command=cmd).pack(side='left',padx=(0,8))
        self.menu();root.bind('<F5>',lambda e:self.recalc());root.bind('<Control-s>',lambda e:self.save());root.bind('<Control-o>',lambda e:self.load())
        self.status=ttk.Label(root,text='Pronto',relief='sunken',anchor='w',padding=(8,4));self.status.pack(side='bottom',fill='x')
        self.pane=FixedInputPane(root);self.pane.pack(fill='both',expand=True,padx=10,pady=(0,6));left=ttk.Frame(self.pane);right=ttk.Frame(self.pane);self.pane.add(left,weight=0);self.pane.add(right,weight=1)
        ttk.Label(left,text='DATI DI INPUT',style='Section.TLabel').pack(anchor='w',padx=4,pady=(4,6));selector=ttk.Frame(left);selector.pack(fill='x',padx=4,pady=3);ttk.Label(selector,text='Elemento da verificare').pack(side='left');self.typevar=tk.StringVar(value=self.current);self.type_widget=ttk.Combobox(selector,textvariable=self.typevar,values=TYPES,state='readonly',width=24);self.type_widget.pack(side='right');self.type_widget.bind('<<ComboboxSelected>>',self.change_type)
        self.input_tabs=ttk.Notebook(left);self.input_tabs.pack(fill='both',expand=True,pady=(6,0));self.vars={t:{k:tk.StringVar(value=str(v)) for k,v in vals.items()} for t,vals in DEFAULT.items()}
        self.input_pages=[];self.scrolls=[];self.build_inputs()
        self.output_tabs=ttk.Notebook(right);self.output_tabs.pack(fill='both',expand=True)
        self.schema_tab=ttk.Frame(self.output_tabs,padding=(6,5));self.output_tabs.add(self.schema_tab,text='SCHEMA');self.schema_pane=ttk.Panedwindow(self.schema_tab,orient='vertical');self.schema_pane.pack(fill='both',expand=True)
        self.canvases={};self.schema_boxes={}
        for key,title in [('section','Sezione trasversale' if self.current!='Nodi' else 'Prospetto'),('long','Vista longitudinale o pianta')]:
            fr=ttk.LabelFrame(self.schema_pane,text=title,padding=(8,6));self.schema_boxes[key]=fr;self.schema_pane.add(fr,weight=1);tools=ttk.Frame(fr);tools.pack(fill='x',pady=(0,4));ttk.Button(tools,text='−',width=3,command=lambda k=key:self.zoom_view(k,1/1.25)).pack(side='left');ttk.Button(tools,text='+',width=3,command=lambda k=key:self.zoom_view(k,1.25)).pack(side='left',padx=3);ttk.Button(tools,text='Adatta',command=lambda k=key:self.reset_zoom(k)).pack(side='left');c=tk.Canvas(fr,bg='white',height=260,highlightthickness=1,highlightbackground='#c7ccd4');c.pack(fill='both',expand=True);self.canvases[key]=c;c.bind('<Configure>',lambda e,k=key:self.draw(k))
        fr=ttk.LabelFrame(self.schema_pane,text='Prospetto laterale / sezione longitudinale',padding=(8,6));self.schema_pane.add(fr,weight=1);self.schema_boxes['side']=fr;c=tk.Canvas(fr,bg='white',height=220,highlightthickness=1,highlightbackground='#c7ccd4');c.pack(fill='both',expand=True);self.canvases['side']=c;c.bind('<Configure>',lambda e:self.draw('side'))
        self.trees={};self.table_boxes={};self.output_labels={}
        for key,title in [('derived','GRANDEZZE DERIVATE'),('checks','VERIFICHE')]:
            fr=ttk.Frame(self.output_tabs,padding=(8,6));self.output_tabs.add(fr,text=title);ttk.Label(fr,text='Grandezze di calcolo' if key=='derived' else 'Verifica dei dettagli costruttivi',style='Section.TLabel').pack(anchor='w',pady=(2,6));box=ttk.LabelFrame(fr,text='Valori calcolati' if key=='derived' else 'Risultati',padding=5);box.pack(fill='both',expand=True);self.table_boxes[key]=box
            columns=('value','unit') if key=='derived' else ('value','status');tree=ttk.Treeview(box,columns=columns,show='tree headings');tree.heading('#0',text='Grandezza');tree.column('#0',width=400,minwidth=200)
            for col,name,width in [('value','Valore',100),('unit','Unità',75),('limit','Condizione richiesta',240),('status','Esito',170)]:
                if col in columns:tree.heading(col,text=name);tree.column(col,width=width,minwidth=width,stretch=False,anchor='e' if col=='value' else 'w')
            vs=ttk.Scrollbar(box,orient='vertical',command=tree.yview);hs=ttk.Scrollbar(box,orient='horizontal',command=tree.xview);tree.configure(yscrollcommand=vs.set,xscrollcommand=hs.set);vs.pack(side='right',fill='y');hs.pack(side='bottom',fill='x');tree.pack(fill='both',expand=True);tree.tag_configure('even',background='#f3f6fa');tree.tag_configure('odd',background='#e7eef5');tree.bind('<<TreeviewSelect>>',self.row_help);self.trees[key]=tree
            if key=='checks':self.outcome=ttk.Label(fr,text='—',font=self.fonts['big'],wraplength=700);self.outcome.pack(anchor='w',pady=(8,4));ttk.Label(fr,text='L’esito comprende esclusivamente i controlli elencati e le dichiarazioni assegnate.',wraplength=700).pack(anchor='w',pady=(0,4))
        notesfr=ttk.Frame(self.output_tabs,padding=8);self.output_tabs.add(notesfr,text='NOTE E RIFERIMENTI');self.notes=tk.Text(notesfr,wrap='word',bg='white',relief='flat',padx=15,pady=15,font=self.fonts['body']);self.notes.pack(fill='both',expand=True)
        self.help=ttk.Label(right,text='Selezionare una riga per leggere le indicazioni.',foreground=BLUE,wraplength=700);self.help.pack(side='bottom',before=self.output_tabs,fill='x',pady=(6,4))
        right.bind('<Configure>',lambda e:(self.help.configure(wraplength=max(180,e.width-12)),self.outcome.configure(wraplength=max(180,e.width-30))))
        for data in self.vars.values():
            for var in data.values():var.trace_add('write',self.changed)
        root.bind_all('<MouseWheel>',self.wheel,add='+');self.loading=False;root.after(80,self.initial)
        standardizza(self)
    def menu(self):
        bar=tk.Menu(self.root);fm=tk.Menu(bar,tearoff=False)
        for label,cmd in [('Apri dati…',self.load),('Salva dati',self.save),('Salva dati con nome…',lambda:self.save(True)),('Esporta CSV…',self.export),('Relazione Word…',self.report),('Esci',self.root.destroy)]:fm.add_command(label=label,command=cmd)
        bar.add_cascade(label='File',menu=fm);cm=tk.Menu(bar,tearoff=False);cm.add_command(label='Calcola   F5',command=self.recalc);cm.add_command(label='Ripristina valori iniziali del modulo',command=self.reset);bar.add_cascade(label='Calcolo',menu=cm);hm=tk.Menu(bar,tearoff=False);hm.add_command(label='Informazioni',command=lambda:messagebox.showinfo('Informazioni','Verifica dettagli costruttivi v1.0\nNTC 2018 §§4.1.6, 7.2.5, 7.4.6 e Circolare 2019.\nLe verifiche resistenti dichiarate sono svolte separatamente.'));bar.add_cascade(label='?',menu=hm);self.root.config(menu=bar)
    def build_inputs(self):
        for t,model in MODEL.items():
            self.widgets[t]={};self.holders[t]={};self.labels[t]=[];self.field_rows[t]={};pages={}
            for f in model['fields']:
                group=f['group']
                if group not in pages:
                    scroll=ScrollFrame(self.input_tabs);pages[group]=scroll;self.scrolls.append(scroll);ttk.Label(scroll.inner,text=group,style='Section.TLabel').pack(anchor='w',padx=5,pady=(8,5))
                inner=pages[group].inner;row=ttk.Frame(inner);row.pack(fill='x',padx=5,pady=2);label=ttk.Label(row,text=f['label']);label.pack(side='left',padx=(0,8));self.labels[t].append(f['label']);unit=ttk.Label(row,text=f['unit'],width=5);unit.pack(side='right',padx=(5,0));holder=ttk.Frame(row,width=185,height=28);holder.pack(side='right');holder.pack_propagate(False);self.holders[t][f['key']]=holder
                if f.get('options'):widget=ttk.Combobox(holder,textvariable=self.vars[t][f['key']],values=f['options'],state='readonly')
                else:widget=tk.Entry(holder,textvariable=self.vars[t][f['key']],relief='flat',bd=0,highlightthickness=1,highlightbackground='#a6a6a6',highlightcolor=BLUE,selectbackground='#c7e1fa',selectforeground='#10233a',insertwidth=1)
                widget.pack(fill='both',expand=True);self.widgets[t][f['key']]=widget;self.field_rows[t][f['key']]=(label,widget,unit)
                for control in [widget,label]:control.bind('<FocusIn>',lambda e,f=f:self.input_help(f),add='+');control.bind('<Enter>',lambda e,f=f:self.input_help(f),add='+')
                widget.bind('<Return>',lambda e:self.recalc())
                if not f.get('options'):
                    widget.bind('<Up>',lambda e,t=t,k=f['key']:self.navigate(t,k,-1));widget.bind('<Down>',lambda e,t=t,k=f['key']:self.navigate(t,k,1))
            self.groups[t]=pages
    def navigate(self,t,k,delta):
        widgets=[w for w in self.widgets[t].values() if w.winfo_ismapped() and str(w.cget('state'))!='disabled'];current=self.widgets[t][k]
        if current in widgets:
            w=widgets[(widgets.index(current)+delta)%len(widgets)];w.focus_set()
            if w.winfo_class()=='Entry':w.selection_range(0,'end')
        return 'break'
    def input_help(self,f):
        if hasattr(self,'help'):self.help.configure(text=f['label']+'. '+f['note'])
    def initial(self):
        try:
            from monitor_dpi import MonitorWindows
            self.monitor=MonitorWindows(self.root)
        except Exception:pass
        self.change_type();self.poll();self.root.after(180,lambda:self.schema_pane.sashpos(0,max(180,self.schema_pane.winfo_height()//2)))
    def poll(self):
        try:
            state=self.monitor.read() if self.monitor else (0,96,(0,0,self.root.winfo_screenwidth(),self.root.winfo_screenheight()))
            if state and state!=self.signature:self.signature=state;self.apply_scale(state[1],state[2])
            self.root.after(400,self.poll)
        except tk.TclError:return
    def apply_scale(self,dpi,work):
        from monitor_dpi import scala_monitor
        self.scale=s=scala_monitor(dpi,work);self.root.tk.call('tk','scaling',s*96/72)
        for k,size in [('body',13),('bold',13),('title',16),('small',12),('big',16)]:self.fonts[k].configure(size=-max(9,round(size*s)))
        for n in ['TkDefaultFont','TkMenuFont','TkTextFont','TkHeadingFont']:
            try:tkfont.nametofont(n).configure(family='Segoe UI',size=-round(13*s))
            except tk.TclError:pass
        self.style.configure('Treeview',rowheight=round(27*s));self.style.configure('Toolbar.TButton',padding=(round(10*s),round(5*s)));self.style.configure('TNotebook.Tab',padding=(round(12*s),round(7*s)))
        n=min([32,48,64,96,128],key=lambda n:abs(n-32*s));self.logo=tk.PhotoImage(file=str(BASE/f'assets/logo{n}.png'));self.logo_label.configure(image=self.logo)
        for t,holders in self.holders.items():
            width=max(self.fonts['body'].measure(option) for f in MODEL[t]['fields'] for option in (f.get('options') or ['0000000,00']))+round(26*s)
            for holder in holders.values():holder.configure(width=round(width),height=round(28*s))
        self.root.update_idletasks();self.fit_left();self.root.update_idletasks()
        self.resize_tables()
        self.root.minsize(min(round(950*s),work[2]-work[0]-20),min(round(600*s),work[3]-work[1]-50))
        if self.monitor:self.monitor.fit(work,s)
        for key in self.canvases:self.draw(key)
    def fit_left(self):
        t=self.current;width=max(self.fonts['body'].measure(l) for l in self.labels[t])+max(h.winfo_reqwidth() for h in self.holders[t].values())+round(100*self.scale)+12;self.pane.sashpos(0,round(width));self.help.configure(wraplength=max(240,self.root.winfo_width()-width-35));self.outcome.configure(wraplength=max(240,self.root.winfo_width()-width-35))
    def resize_tables(self):
        for key,tree in self.trees.items():
            labels=[tree.item(i,'text') for i in tree.get_children()];tree.column('#0',width=max([round(320*self.scale)]+[self.fonts['body'].measure(t)+round(30*self.scale) for t in labels]));tree.column('value',width=round(100*self.scale),minwidth=round(85*self.scale))
            if key=='derived':tree.column('unit',width=round(75*self.scale),minwidth=round(65*self.scale))
            else:tree.column('status',width=self.fonts['body'].measure('Non applicabile')+round(30*self.scale),minwidth=self.fonts['body'].measure('Non soddisfatta')+round(20*self.scale))
    def change_type(self,event=None):
        self.current=self.typevar.get();self.zoom={'section':1,'long':1,'side':1}
        self.schema_boxes['section'].configure(text='Prospetto del nodo' if self.current=='Nodi' else 'Sezione trasversale')
        self.schema_boxes['long'].configure(text='Pianta delle armature' if self.current=='Fondazioni superficiali' else 'Pianta del nodo' if self.current=='Nodi' else 'Tratto longitudinale')
        order=['long','section','side'] if self.current in ('Nodi','Fondazioni superficiali') else ['section','long']
        for child in self.schema_pane.panes():self.schema_pane.forget(child)
        for key in order:self.schema_pane.add(self.schema_boxes[key],weight=1)
        for tab in self.input_tabs.tabs():self.input_tabs.forget(tab)
        for group,page in self.groups[self.current].items():
            name=group.replace('Input generali','Generali').replace('Armature longitudinali','Longitudinali').replace('Armature trasversali','Trasversali').replace('Armature e zona dissipativa','Armature').replace('Collegamenti e spostamenti','Collegamenti').replace('Confinamento completo','Confinamento')
            self.input_tabs.add(page,text=name)
        self.root.update_idletasks();self.fit_left();self.recalc()
    def changed(self,*args):
        if self.loading:return
        if self.pending:self.root.after_cancel(self.pending)
        self.pending=self.root.after(300,self.recalc)
    def parameters(self,t=None):return {k:v.get() for k,v in self.vars[t or self.current].items()}
    def dependencies(self):
        t=self.current;p=self.parameters();states={}
        if t=='Pilastri':states.update(phi_lat=float(p.get('n_lat',0).replace(',','.'))>0 if p.get('n_lat','').replace('.','',1).isdigit() else True)
        if t=='Nodi':states.update({k:p['sovrapp']=='Sì' for k in ['l_prov','l_req','interferro']})
        if t=='Fondazioni superficiali':states.update(ampl=p['metodo']=='Amplificazione')
        if t=='Pali':states.update({k:p['capacita_non_esclusa']=='Sì' for k in ['l_zona','ratio_taglio','ratio_normale','ratio_momento','posizione']})
        for k,enabled in states.items():
            f=next(f for f in MODEL[t]['fields'] if f['key']==k);self.widgets[t][k].configure(state=('readonly' if f.get('options') else 'normal') if enabled else 'disabled')
    def recalc(self):
        if self.pending:self.root.after_cancel(self.pending);self.pending=None
        self.dependencies()
        for tr in self.trees.values():tr.delete(*tr.get_children())
        self.table_rows={}
        try:self.result=calculate(self.current,self.parameters())
        except ValueError as e:self.result=None;self.status.configure(text=str(e));self.outcome.configure(text='DATI DA CORREGGERE',foreground=NO);self.set_notes('Correggere gli input per aggiornare i risultati.');self.draw_all();return
        r=self.result
        for key,data in [('derived',r['derived']),('checks',r['checks'])]:
            tree=self.trees[key]
            for i,row in enumerate(data):
                vals=(fmt(row['value']),row['unit']) if key=='derived' else (fmt(row['value']),row['status']);iid=tree.insert('','end',text=(row['key']+' — ' if key=='derived' else '')+row['name'],values=vals,tags=('even' if i%2==0 else 'odd',));self.table_rows[(str(tree),iid)]=row
            texts=[(x['key']+' — ' if key=='derived' else '')+x['name'] for x in data];width=max([round(320*self.scale)]+[self.fonts['body'].measure(x)+round(30*self.scale) for x in texts]);tree.column('#0',width=width)
            if key=='checks':tree.column('status',width=self.fonts['body'].measure('Non soddisfatta')+round(30*self.scale))
        self.outcome.configure(text=r['status'],foreground=OK if r['ok'] else NO);self.status.configure(text=f"{self.current}: {r['failed']} controlli non soddisfatti o dichiarazioni da confermare.")
        self.set_notes('\n\n'.join(r['notes'])+'\n\nFORMULE\n\n'+'\n\n'.join(r['formulas'])+'\n\nRiferimenti: NTC 2018 §§4.1.6, 7.2.5 e 7.4.6; Circolare 21 gennaio 2019 n. 7. Gli indici hanno versi diversi: la condizione richiesta è indicata accanto a ogni controllo. Gli arrotondamenti sono solo di visualizzazione.');self.draw_all()
    def set_notes(self,text):self.notes.configure(state='normal');self.notes.delete('1.0','end');self.notes.insert('1.0',text);self.notes.configure(state='disabled')
    def row_help(self,event):
        tr=event.widget;sel=tr.selection()
        if sel:
            row=self.table_rows.get((str(tr),sel[0]),{});self.help.configure(text=row.get('name','')+'. '+row.get('limit','')+'. '+row.get('note','')+(' Riferimento: '+row['ref'] if row.get('ref') else ''))
    def zoom_view(self,key,factor):self.zoom[key]=max(.4,min(5,self.zoom[key]*factor));self.draw(key)
    def reset_zoom(self,key):self.zoom[key]=1;self.draw(key)
    def draw(self,key):
        if hasattr(self,'canvases') and key in self.canvases:schema.draw(self.canvases[key],self.result,key,self.scale,self.zoom.get(key,1))
    def draw_all(self):
        for key in self.canvases:self.draw(key)
    def wheel(self,event):
        w=event.widget
        while w:
            for scroll in self.scrolls:
                if w is scroll.inner or w is scroll.canvas:scroll.canvas.yview_scroll(-int(event.delta/120),'units');return 'break'
            w=getattr(w,'master',None)
    def reset(self):
        self.loading=True
        for k,v in DEFAULT[self.current].items():self.vars[self.current][k].set(v)
        self.loading=False;self.recalc()
    def save(self,as_new=False):
        path=self.file if self.file and not as_new else filedialog.asksaveasfilename(defaultextension='.vdett',filetypes=[('Dati dettagli costruttivi','*.vdett')])
        if not path:return
        try:
            Path(path).write_text(json.dumps(dict(version=1,active=self.current,modules={t:self.parameters(t) for t in TYPES}),ensure_ascii=False,indent=2),encoding='utf-8');self.file=path;self.status.configure(text='Dati salvati: '+path)
        except OSError as e:messagebox.showerror('Salvataggio',str(e))
    def load(self):
        path=filedialog.askopenfilename(filetypes=[('Dati dettagli costruttivi','*.vdett')])
        if not path:return
        try:
            data=json.loads(Path(path).read_text(encoding='utf-8'));active=data['active'];modules={t:DEFAULT[t]|data['modules'].get(t,{}) for t in TYPES}
            if active not in TYPES:raise ValueError('Modulo non disponibile')
            for t in TYPES:calculate(t,modules[t])
            self.loading=True
            for t in TYPES:
                for k,v in modules[t].items():
                    if k in self.vars[t]:self.vars[t][k].set(v)
            self.typevar.set(active);self.loading=False;self.file=path;self.change_type()
        except (OSError,ValueError,KeyError,TypeError) as e:self.loading=False;messagebox.showerror('Apertura dati',str(e))
    def export(self):
        self.recalc()
        if not self.result:return
        path=filedialog.asksaveasfilename(defaultextension='.csv',filetypes=[('CSV','*.csv')])
        if not path:return
        try:
            with open(path,'w',newline='',encoding='utf-8-sig') as f:
                w=csv.writer(f,delimiter=';');w.writerow(['Modulo',self.current]);w.writerow(['Grandezza','Valore','Unità','Condizione','Esito','Riferimento'])
                for row in self.result['derived']+self.result['checks']:w.writerow([row['name'],fmt(row['value']),row['unit'],row.get('limit',''),row.get('status',''),row.get('ref','')])
                w.writerow([self.result['status']])
        except OSError as e:messagebox.showerror('CSV',str(e))
    def report(self):
        self.recalc()
        if not self.result:return
        path=filedialog.asksaveasfilename(defaultextension='.docx',filetypes=[('Relazione Word','*.docx')])
        if not path:return
        try:
            from relazione import create_report
            create_report(path,self.current,self.parameters());messagebox.showinfo('Relazione','Relazione creata.\n'+path)
        except (OSError,ValueError,KeyError) as e:messagebox.showerror('Relazione',f'Relazione non creata: {e}')
if __name__=='__main__' and '--verify-standard' in sys.argv:
    from verifica_standard import check
    check(sys.argv[sys.argv.index('--verify-standard')+1])
    sys.exit(0)
if __name__=='__main__':
    high_dpi();root=tk.Tk();app=App(root)
    if '--smoke-test' in sys.argv:root.after(2000,root.destroy)
    root.mainloop()
