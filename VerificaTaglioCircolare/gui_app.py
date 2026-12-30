"""Standalone Tk desktop interface. Runtime requires only Python standard library."""
from standard_comune import FixedInputPane,standardizza
import ctypes,csv,json,os,sys,tkinter as tk
from tkinter import ttk,filedialog,messagebox,font as tkfont
from campi import *
from calc_engine import calculate,InputError
import schema
from pannello_esito import barre_esito,riga

BG='#f4f6f9';HEADER='#10233a';BLUE='#1a4d7a';OK='#0a7a2a';NO='#b30000'
def abilita_alta_risoluzione():
    if sys.platform!='win32':return
    try:ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID('Marco.TaglioCircolare.1_3')
    except (OSError,AttributeError):pass
    try:
        f=ctypes.windll.user32.SetProcessDpiAwarenessContext;f.argtypes=[ctypes.c_void_p];f.restype=ctypes.c_bool
        if f(ctypes.c_void_p(-4)):return
    except Exception:pass
    try:ctypes.windll.shcore.SetProcessDpiAwareness(1)
    except Exception:
        try:ctypes.windll.user32.SetProcessDPIAware()
        except Exception:pass

INPUT_LABELS={'tipo':'tipo w — Armatura trasversale','mu':'μΔ — Duttilità di spostamento','eps_corda':'εcorda — Deformazione media corde',
 'classe_w':'Classe duttilità armatura trasversale','fyk':'fyk — Snervamento longitudinale','fywk':'fywk — Snervamento trasversale',
 'gamma_c':'γC — Coefficiente calcestruzzo','gamma_s':'γS — Coefficiente acciaio','Dlower':'Dlower — Aggregato inferiore','classe_el':'Classe elemento sismico',
 'phi_l':'ϕl — Diametro barre longitudinali','phi_w':'ϕw — Diametro staffa / spirale','s':'s — Passo armatura trasversale',
 'metodo_z':'Metodo di determinazione di z','fylm':'fyl,m — Snervamento medio longitudinale','fywm':'fyw,m — Snervamento medio trasversale',
 'zman':'zman — Braccio interno manuale','nu':'ν — Fattore di schiacciamento'}
class ScrollFrame(ttk.Frame):
    def __init__(self,parent):
        super().__init__(parent)
        self.canvas=tk.Canvas(self,background=BG,highlightthickness=0)
        bar=ttk.Scrollbar(self,orient='vertical',command=self.canvas.yview)
        self.canvas.configure(yscrollcommand=bar.set)
        self.inner=ttk.Frame(self.canvas,padding=6)
        self.win=self.canvas.create_window(0,0,window=self.inner,anchor='nw')
        self.canvas.pack(side='left',fill='both',expand=True);bar.pack(side='right',fill='y')
        self.inner.bind('<Configure>',lambda e:self.canvas.configure(scrollregion=self.canvas.bbox('all')))
        self.canvas.bind('<Configure>',lambda e:self.canvas.itemconfigure(self.win,width=e.width))

class TaglioCircolareApp(tk.Tk):
    def __init__(self,construction='Nuovo'):
        super().__init__()
        dpi=self.winfo_fpixels('1i');self.tk.call('tk','scaling',dpi/72)
        self.scale=max(1,dpi/96);self.vars={};self.entries={};self.output_vars={};self.result=None;self.project=None;self.timer=None;self.dirty=False;self.loading=True
        for name in ('TkDefaultFont','TkTextFont','TkMenuFont','TkHeadingFont'):
            tkfont.nametofont(name).configure(family='Segoe UI',size=10)
        self.title(APP_NAME+' v'+VERSIONE);self.geometry('1440x920');self.minsize(1100,740);self.configure(background=BG)
        try:self.iconbitmap(resource_path('assets','icona.ico'))
        except tk.TclError:pass
        size=64
        self.logo_source=tk.PhotoImage(file=resource_path('assets',f'logo_{size}.png'));self.logo=self.logo_source.subsample(2)
        style=ttk.Style(self);style.theme_use('clam')
        style.configure('.',font=('Segoe UI',10),background=BG)
        style.configure('TEntry',fieldbackground='white',foreground=HEADER,insertcolor=HEADER,selectbackground='#c8dcef',selectforeground=HEADER,borderwidth=1)
        style.map('TEntry',fieldbackground=[('disabled','#e6eaf0')],foreground=[('disabled','#596477')])
        style.configure('TCombobox',fieldbackground='white',foreground=HEADER,selectforeground=HEADER,selectbackground='#c8dcef',borderwidth=1)
        style.map('TCombobox',fieldbackground=[('readonly','white'),('disabled','#e6eaf0')],foreground=[('readonly',HEADER),('disabled','#596477')])
        style.configure('Treeview',rowheight=int(24*self.scale),font=('Segoe UI',10),background='white',fieldbackground='white',borderwidth=1)
        style.map('Treeview',background=[('selected','#d6e5f4')],foreground=[('selected',HEADER)])
        style.configure('Treeview.Heading',font=('Segoe UI',10,'bold'),background='#e5ebf2',borderwidth=1)
        style.configure('TLabelframe.Label',font=('Segoe UI',10,'bold'),foreground=BLUE)
        style.configure('TNotebook.Tab',padding=(12,8),font=('Segoe UI',10))
        self.build_menu();self.build_layout();self.vars['costruzione'].set(construction);self.bind('<MouseWheel>',self.wheel)
        self.bind('<F5>',lambda e:self.recalculate());self.bind('<Control-s>',lambda e:self.save());self.bind('<Control-o>',lambda e:self.open())
        self.protocol('WM_DELETE_WINDOW',self.close)
        self.loading=False;self.recalculate()
        from adattamento_monitor import MonitorAdapter
        self.monitor_adapter=MonitorAdapter(self)
        standardizza(self)

    def build_menu(self):
        menu=tk.Menu(self);file=tk.Menu(menu,tearoff=0)
        for label,cmd in [('Nuovo',self.new),('Apri…',self.open),('Salva',self.save),('Salva con nome…',lambda:self.save(True)),('Esporta risultati CSV…',self.export_csv),('Relazione di calcolo…',self.report)]:file.add_command(label=label,command=cmd)
        file.add_separator();file.add_command(label='Esci',command=self.close);menu.add_cascade(label='File',menu=file)
        calc=tk.Menu(menu,tearoff=0);calc.add_command(label='Calcola  F5',command=self.recalculate);calc.add_command(label='Ripristina esempio',command=self.new);menu.add_cascade(label='Calcolo',menu=calc)
        help=tk.Menu(menu,tearoff=0);help.add_command(label='Informazioni e campo di applicazione',command=self.about);menu.add_cascade(label='?',menu=help);self.configure(menu=menu)

    def build_layout(self):
        head=tk.Frame(self,background=HEADER);head.pack(fill='x')
        tk.Label(head,image=self.logo,background=HEADER).pack(side='left',padx=(12,10),pady=5)
        tk.Label(head,text=APP_NAME,background=HEADER,foreground='white',font=('Segoe UI',12,'bold')).pack(side='left',padx=2,pady=6)
        tk.Label(head,text='   |   '+AUTORE,background=HEADER,foreground='#c8d8ea',font=('Segoe UI',10,'italic')).pack(side='left',padx=8)
        toolbar=ttk.Frame(self,padding=(10,7));toolbar.pack(fill='x')
        for text,cmd in [('Calcola',self.recalculate),('Apri',self.open),('Salva',self.save),('Esporta CSV',self.export_csv),('Relazione di calcolo',self.report)]:ttk.Button(toolbar,text=text,command=cmd).pack(side='left',padx=4)
        self.status=tk.StringVar()
        paned=FixedInputPane(self);self.main=paned;paned.pack(fill='both',expand=True,padx=10,pady=(0,5))
        left=ttk.Frame(paned);right=ttk.Frame(paned);paned.add(left,weight=0);paned.add(right,weight=1)
        left.configure(width=470);left.pack_propagate(False)
        ttk.Label(left,text='DATI DI INPUT',font=('Segoe UI',12,'bold'),foreground=BLUE).pack(anchor='w',padx=8,pady=6)
        choice=ttk.Frame(left,padding=6);choice.pack(fill='x');self.add_input(choice,0,'costruzione','Tipo di costruzione','—')
        inputs=ttk.Notebook(left);self.input_notebook=inputs;inputs.pack(fill='both',expand=True)
        self.scrolls=[]
        for page in ('Azioni','Materiali','Geometria','Esistente','Letteratura'):
            sf=ScrollFrame(inputs);inputs.add(sf,text=page);self.scrolls.append(sf)
        for section in SECTIONS['Dati Input']:
            rows=[k for k in section['rows'] if k in PUBLIC and PUBLIC[k] not in ('alpha_c','Es','eps_corda','eps_x')]
            if not rows:continue
            title=section['title'];first=META[rows[0]]['row']
            page=0 if first<10 else 1 if first<26 else 2 if first<63 else 3
            if first==22:page=1
            for key in rows:
                public=PUBLIC[key];targetpage=4 if public in ('eps_x','sx','ag') else page
                target=self.scrolls[targetpage].inner
                self.add_input(target,len(target.grid_slaves())//3,public,INPUT_LABELS.get(public,META[key]['label']),META[key]['unit'])
                target.columnconfigure(0,weight=1);target.columnconfigure(1,minsize=145)
        self.add_input(self.scrolls[0].inner,40,'MEd','MEd — Momento alla sezione (+ sopra)','kNm')
        for row,key,label in [(40,'eps_c2','εc2 — Inizio plateau cls'),(41,'eps_cu','εcu — Limite compressione cls'),(42,'eps_su','εsu — Limite deformazione acciaio')]:
            self.add_input(self.scrolls[1].inner,row,key,label,'—')
        existing=self.scrolls[3].inner
        self.add_input(existing,40,'ec8_elemento','EC8-3 — Tipo di elemento','—')
        self.add_input(existing,41,'VR_ec2_2004','VRd,EC2:2004 — Resistenza esterna','kN')
        for row,key,label,unit in [(40,'fx_mcft','fx — Tensione normale pannello (+ trazione)','MPa'),(41,'Asx_mcft','Asx — Area longitudinale (0 = automatica)','mm²'),(42,'eps_mcft_max','εx,max — Limite ricerca SMCFT','—')]:
            self.add_input(self.scrolls[4].inner,row,key,label,unit)
        self.notebook=ttk.Notebook(right);self.notebook.pack(fill='both',expand=True)
        self.canvases=[];self.trees={}
        frame=ttk.Frame(self.notebook);self.notebook.add(frame,text='Schema')
        canvas=tk.Canvas(frame,background='white',highlightthickness=0);canvas.pack(fill='both',expand=True);self.canvases.append((canvas,False));canvas.bind('<Configure>',lambda e:self.redraw())
        for sheet,title in [('Dati Input','Grandezze'),('Taglio Nuovo','Nuovo'),('Taglio Esistente','Esistente'),('Taglio Letteratura','Letteratura')]:
            frame=ttk.Frame(self.notebook);self.notebook.add(frame,text=title);self.trees[sheet]=self.make_tree(frame)
        frame=ttk.Frame(self.notebook);self.notebook.add(frame,text='Confronto');self.intertree=self.make_tree(frame)
        ef=ttk.Frame(self.notebook);self.notebook.add(ef,text='Equilibrio N-M');self.equilibrium_tree=self.make_tree(ef);self.notebook.insert(2,ef)
        self.esito=barre_esito(frame,'Percorsi di verifica — sfruttamento VEd/VRd',padx=8,pady=8)  # in cima alla scheda Confronto
        self.detail=tk.StringVar(value='Seleziona una grandezza per visualizzarne la descrizione.')
        self.detail_label=ttk.Label(right,textvariable=self.detail,wraplength=850,foreground=BLUE,padding=(8,8));self.detail_label.pack(fill='x');right.bind('<Configure>',lambda e:self.detail_label.configure(wraplength=max(230,e.width-20)))
        self.warning=tk.StringVar()
        self.after(50,lambda:paned.sashpos(0,560))

    def add_input(self,parent,row,key,label,unit):
        ttk.Label(parent,text=label).grid(row=row,column=0,sticky='w',padx=(0,8),pady=4)
        var=tk.StringVar(value=str(DEFAULT_INPUTS[key]).replace('.',','));self.vars[key]=var
        widget=ttk.Combobox(parent,textvariable=var,values=CHOICES[key],state='readonly',width=1) if key in CHOICES else tk.Entry(parent,textvariable=var,width=1,justify='right',font=('Segoe UI',10),relief='flat',bd=0,highlightthickness=1,highlightbackground='#a6a6a6',highlightcolor=BLUE,selectbackground='#c8def4',selectforeground=HEADER)
        widget.grid(row=row,column=1,sticky='ew',pady=4);self.entries[key]=widget
        ttk.Label(parent,text=unit,width=4).grid(row=row,column=2,sticky='w',padx=(5,0))
        var.trace_add('write',self.changed)
        if key not in CHOICES:
            widget.bind('<Up>',lambda e,k=key:self.navigate(k,-1));widget.bind('<Down>',lambda e,k=key:self.navigate(k,1))

    def navigate(self,key,direction):
        widgets=[w for w in self.entries.values() if str(w['state'])!='disabled' and w.winfo_viewable()];current=self.entries[key]
        target=widgets[(widgets.index(current)+direction)%len(widgets)];target.focus_set()
        if isinstance(target,(tk.Entry,ttk.Entry)):target.selection_range(0,'end')
        for sf in self.scrolls:
            if str(target).startswith(str(sf)):
                y=target.winfo_rooty()-sf.inner.winfo_rooty();top=sf.canvas.canvasy(0);height=sf.canvas.winfo_height()
                if y<top or y+target.winfo_height()>top+height:
                    sf.canvas.yview_moveto(max(0,(y-height/3)/max(1,sf.inner.winfo_height())))
        return 'break'

    def make_tree(self,frame):
        tree=ttk.Treeview(frame,columns=('value','unit','status'),show='tree headings',selectmode='browse')
        for col,title,width in [('#0','Grandezza',330),('value','Valore',155),('unit','Unità',85),('status','Esito',180)]:
            tree.heading(col,text=title);tree.column(col,width=width,minwidth=70,anchor='w' if col in ('#0','status') else 'e',stretch=True)
        bar=ttk.Scrollbar(frame,orient='vertical',command=tree.yview);bottom=ttk.Scrollbar(frame,orient='horizontal',command=tree.xview)
        tree.configure(yscrollcommand=bar.set,xscrollcommand=bottom.set);bottom.pack(side='bottom',fill='x');bar.pack(side='right',fill='y');tree.pack(fill='both',expand=True)
        for tag,color in [('ok',OK),('no',NO),('section',BLUE),('na','#6f7782')]:tree.tag_configure(tag,foreground=color,background='#eaf0f6' if tag=='section' else 'white')
        tree.bind('<<TreeviewSelect>>',self.selection);tree.bind('<Configure>',lambda e:self.size_columns(e.widget))
        return tree

    def size_columns(self,tree):
        scale=self.scale;f=tkfont.Font(font=ttk.Style(self).lookup('Treeview','font') or ('Segoe UI',10))
        required=max([300*scale]+[f.measure(tree.item(i,'text'))+20 for i in tree.get_children() if 'section' not in tree.item(i,'tags')])
        tree.column('value',width=round(90*scale),minwidth=round(70*scale),stretch=False)
        tree.column('unit',width=round(48*scale),minwidth=round(40*scale),stretch=False)
        status_width=max([210*scale]+[f.measure(str(tree.set(i,'status')))+24*scale for i in tree.get_children()])
        tree.column('status',width=round(status_width),minwidth=round(150*scale),stretch=False)
        tree.column('#0',width=round(max(required,tree.winfo_width()-138*scale-status_width-18)),minwidth=round(required),stretch=False)

    def selection(self,event):
        selected=event.widget.selection()
        if selected:
            meta=META.get(selected[0],getattr(self,'extra_notes',{}).get(selected[0],{}));label=meta.get('label',event.widget.item(selected[0],'text'));note=meta.get('note','')
            outcome=event.widget.set(selected[0],'status')
            self.detail.set(label+(' — '+outcome if outcome else '')+(' — '+note if note else ''))

    def wheel(self,event):
        widget=event.widget
        for sf in self.scrolls:
            if str(widget).startswith(str(sf)):
                sf.canvas.yview_scroll(-int(event.delta/120),'units');return 'break'

    def changed(self,*args):
        if self.loading:return
        self.dirty=True
        self.update_enabled()
        if self.timer:self.after_cancel(self.timer)
        self.timer=self.after(350,self.recalculate)

    def read_inputs(self):return {k:v.get() for k,v in self.vars.items()}
    def recalculate(self):
        if self.timer:self.after_cancel(self.timer)
        self.timer=None
        try:self.result=calculate(self.read_inputs())
        except InputError as exc:
            self.result=None;self.status.set('INPUT DA CONTROLLARE');self.warning.set(str(exc));self.detail.set('Dati da correggere: '+str(exc));self.clear_results();self.esito.svuota('INPUT DA CONTROLLARE');return False
        if self.detail.get().startswith('Dati da correggere:'):self.detail.set('Seleziona una grandezza per visualizzarne la descrizione.')
        if self.result.get('equilibrium'):
            self.loading=True
            try:
                for k in ('x','zman'):self.vars[k].set(fmt(self.result['equilibrium']['x' if k=='x' else 'z']))
            finally:self.loading=False
        self.status.set(self.result['status']);self.warning.set('  '.join(self.result['warnings']))
        self.update_enabled();self.populate();self.redraw();return True

    def update_enabled(self):
        p=self.read_inputs()
        existing=p['costruzione']=='Esistente'
        self.input_notebook.tab(3,state='normal' if existing else 'disabled');self.input_notebook.tab(4,state='normal' if existing else 'disabled')
        for sheet in ('Taglio Esistente','Taglio Letteratura'):self.notebook.tab(self.trees[sheet].master,state='normal' if existing else 'disabled')
        self.notebook.tab(self.trees['Taglio Nuovo'].master,state='disabled' if existing else 'normal')
        if not existing and self.input_notebook.index(self.input_notebook.select())in (3,4):self.input_notebook.select(0)
        if self.notebook.tab(self.notebook.select(),'state')=='disabled':self.notebook.select(0)
        for k in ('MEd','eps_c2','eps_cu','eps_su'):self.entries[k].configure(state='normal' if p['metodo_z']=='Equilibrio N-M' else 'disabled')
        self.entries['x'].configure(state='disabled' if p['metodo_z']=='Equilibrio N-M' else 'normal')
        rules={'zman':p['metodo_z']=='Manuale','MR1':existing and p['stato']=='Plasticizzate','MR2':existing and p['stato']=='Plasticizzate','s':p['tipo']!='Assente'}
        for key in ('ambito','LC','stato','L','fcm','fylm','fywm','ec8_elemento','VR_ec2_2004','mu','classe_el','eps_x','sx','ag','fx_mcft','Asx_mcft','eps_mcft_max'):rules[key]=existing
        for key,on in rules.items():
            if key in self.entries:self.entries[key].configure(state=('readonly' if key in CHOICES else 'normal') if on else 'disabled')


    def clear_results(self):
        for tree in list(self.trees.values())+[self.intertree,self.equilibrium_tree]:tree.delete(*tree.get_children())
        for canvas,_ in self.canvases:canvas.delete('all')
    def populate(self):
        self.clear_results();values=self.result['values']
        limits={'Dati Input':100,'Taglio Nuovo':30,'Taglio Esistente':43,'Taglio Letteratura':43}
        for sheet,tree in self.trees.items():
            for i,section in enumerate(SECTIONS[sheet]):
                keys=[k for k in section['rows'] if META[k]['row']<=limits[sheet] and (sheet!='Dati Input' or k not in PUBLIC)]
                if not keys:continue
                tree.insert('', 'end',iid=f'{sheet}_{i}',text=section['title'],tags=('section',))
                for key in keys:
                    m=META[key];value=values[key];status=isinstance(value,str) and any(x in value for x in ('SODDISFATTA','SODDISFATTO','FAVOREVOLE','CAMPO','DISPONIBILE','CONVERGENZA','NON OK','OK','DA COMPLETARE','DA VERIFICARE','PRELIMINARE','NON APPLICABILE','NON VALUTABILE'))
                    tag='no' if isinstance(value,str) and any(x in value for x in ('NON SODDISFATTA','NON SODDISFATTO','SFAVOREVOLE','FUORI CAMPO','NON DISPONIBILE','NON OK')) else 'na' if isinstance(value,str) and ('PRELIMINARE' in value or 'LETTERATURA' in value or 'INDICATIVO' in value or 'NON VALIDATA' in value or 'DA COMPLETARE' in value or 'DA VERIFICARE' in value or 'NON VALUTABILE' in value or 'NON APPLICABILE' in value) else 'ok' if status else ''
                    tree.insert('','end',iid=key,text=m['label'],values=('' if status else fmt(value),m['unit'],fmt(value) if status else ''),tags=(tag,))
        for item in self.result['summary']:
            if ptype:=self.result['inputs'].get('costruzione'):
                if ptype=='Nuovo' and not item['name'].startswith('Nuovo'):continue
                if ptype=='Esistente' and item['name'].startswith('Nuovo'):continue
            text=item['status'];tag='no' if any(x in text for x in ('NON SODDISFATTA','NON SODDISFATTO','SFAVOREVOLE','NON DISPONIBILE','FUORI CAMPO')) else 'na' if any(x in text for x in ('PRELIMINARE','LETTERATURA','NON VALIDATA','INDICATIVO','DA COMPLETARE','DA VERIFICARE','NON VALUTABILE','NON APPLICABILE')) else 'ok'
            self.intertree.insert('','end',text=item['name'],values=(fmt(item['resistance']),'kN',text),tags=(tag,))
        self.populate_esito()
        self.extra_notes={}
        self.populate_equilibrium()
        self.populate_inscribed()
        self.populate_mcft()
        self.intertree.heading('status',text='Esito del percorso')
        self.size_columns(self.intertree)
        self.intertree.insert('','end',text='Esiti indipendenti; nessuna capacità unica per tutti i modelli',tags=('section',))
        for tree in list(self.trees.values())+[self.intertree,self.equilibrium_tree]:self.size_columns(tree)
    def populate_esito(self):
        """Barre di sfruttamento nella scheda Confronto: percorsi del riepilogo."""
        righe=[];normative=[]
        ptype=self.result['inputs'].get('costruzione')
        for item in self.result['summary']:
            if ptype=='Nuovo' and not item['name'].startswith('Nuovo'):continue
            if ptype=='Esistente' and item['name'].startswith('Nuovo'):continue
            text=item['status'];stima='LETTERATURA' in text or item['name'].startswith('SMCFT')
            no=any(x in text for x in ('NON SODDISFATTA','NON SODDISFATTO','SFAVOREVOLE','FUORI CAMPO'))
            si=not no and any(x in text for x in ('SODDISFATTA','SODDISFATTO','FAVOREVOLE'))
            ok=None if stima or not (si or no) else si
            eta=item.get('ratio');eta=eta if isinstance(eta,(int,float)) and eta==eta else None
            res=item.get('resistance');res=res if isinstance(res,(int,float)) and res==res else None
            righe.append(riga(item['name'],item.get('action'),res,'kN',eta=eta,ok=ok,stato=text))
            if not stima:normative.append(ok)
        self.esito.mostra(righe,ok=bool(normative) and all(x is True for x in normative),titolo_ok='VERIFICHE NORMATIVE SODDISFATTE',titolo_no='VERIFICHE NORMATIVE NON SODDISFATTE' if False in normative else 'VERIFICHE NORMATIVE DA COMPLETARE')

    def populate_equilibrium(self):
        tree=self.equilibrium_tree;e=self.result.get('equilibrium')
        if not e:
            tree.insert('','end',text='Seleziona Equilibrio N-M nel metodo di determinazione di z')
            return
        tree.insert('','end',text='SEZIONE CIRCOLARE INTERA — N-M',tags=('section',))
        for key,label,unit in [('x','x — Profondità asse neutro','mm'),('z','z,NM — Braccio della sezione circolare','mm'),('N_internal','Nint — Risultante normale interna','kN'),('M_internal','Mint — Momento interno','kNm'),('residual_N','ΔN — Residuo equilibrio normale','kN'),('residual_M','ΔM — Residuo equilibrio momento','kNm'),('C','C — Risultante compressione','kN'),('T','T — Risultante trazione','kN'),('fcd','fcd — Resistenza cls adottata','MPa'),('fyd','fyd — Resistenza acciaio adottata','MPa'),('eps_c_max','εc,max — Deformazione compressa massima','—'),('eps_s_max','|εs|max — Deformazione acciaio massima','—')]:
            tree.insert('','end',text=label,values=(fmt(e[key]),unit,''))
        tree.insert('','end',text='Esito equilibrio N-M',values=('','','VERIFICA SODDISFATTA'),tags=('ok',))
        tree.insert('','end',text='Strisce di integrazione adottate',values=(str(e['slices']),'',''))
        tree.insert('','end',text='Variazione relativa al raffinamento N-M',values=(fmt(e['mesh_error']),'—',''))
        for name,ok in e['checks'].items():
            tree.insert('','end',text=name,values=('','','VERIFICA SODDISFATTA' if ok else 'VERIFICA NON SODDISFATTA'),tags=('ok' if ok else 'no',))


    def populate_inscribed(self):
        from risultati_inscritta import ROWS,NOTES
        t=self.equilibrium_tree;s=self.result.get('inscribed')
        if s is None:return
        t.insert('','end',text='SEZIONE INSCRITTA — EC2 8.2.3',tags=('section',))
        for key,label,unit in ROWS:
            if key not in s:continue
            iid='inscribed_'+key;t.insert('','end',iid=iid,text=label,values=(fmt(s[key]),unit,''))
            self.extra_notes[iid]={'label':label,'note':NOTES.get(key,'')}
        if s.get('converged'):
            t.insert('','end',text='Profondità iniziali adottate nella ricerca',values=(str(s['depth_steps']),'',''))
            t.insert('','end',text='Variazione relativa al raffinamento sezione',values=(fmt(s['mesh_error']),'—',''))
        for i,(name,ok) in enumerate(s['checks'].items()):
            iid='inscribed_check_'+str(i);t.insert('','end',iid=iid,text=name,values=('','','VERIFICA SODDISFATTA' if ok else 'VERIFICA NON SODDISFATTA'),tags=('ok' if ok else 'no',))
            self.extra_notes[iid]={'label':name,'note':'Controllo del modello locale con armatura trasversale. '+NOTES.get('checks','')}
        t.insert('','end',text='Esito sezione inscritta EC2',values=('','',s['status']),tags=('ok' if s['status']=='VERIFICA SODDISFATTA' else 'no' if s['status']=='VERIFICA NON SODDISFATTA' else 'na',))

    def populate_mcft(self):
        from mcft_iterativa import ROWS
        t=self.trees['Taglio Letteratura'];m=self.result['mcft']
        t.insert('','end',text='SMCFT ITERATIVA — CONTROLLI DEL PANNELLO',tags=('section',))
        for key,label,unit in ROWS:
            if key in m:
                iid='mcft_'+key;t.insert('','end',iid=iid,text=label,values=(fmt(m[key]),unit,''))
                self.extra_notes[iid]={'label':label,'note':'Procedimento §2.5 con fx assegnata e fz=0, proprietà medie. '+('Ramo governante: '+m['branch'] if 'branch' in m else m['status'])}
        if 'branch' in m:t.insert('','end',text='Ramo governante SMCFT',values=('','',m['branch']))
        for name,ok in m['checks'].items():
            t.insert('','end',text=name,values=('','','VERIFICA SODDISFATTA' if ok else 'VERIFICA NON SODDISFATTA'),tags=('ok' if ok else 'no',))
        t.insert('','end',text='Esito del pannello SMCFT',values=('','',m['status']),tags=('ok' if m['status']=='VERIFICA SODDISFATTA' else 'no' if m['status'].startswith('VERIFICA NON SODDISFATTA') else 'na',))

    def redraw(self):
        for canvas,reinforcement in self.canvases:schema.draw(canvas,self.result,reinforcement)

    def load_values(self,data):
        calculate(data) # validate before replacing the current document
        self.loading=True
        try:
            for key,var in self.vars.items():var.set(str(data.get(key,DEFAULT_INPUTS[key])).replace('.',','))
        finally:self.loading=False
        self.recalculate()
    def discard_ok(self):return not self.dirty or messagebox.askyesno('Dati modificati','Continuare senza salvare le modifiche?',parent=self)
    def new(self):
        if not self.discard_ok():return
        self.load_values(dict(DEFAULT_INPUTS,costruzione=self.vars['costruzione'].get()));self.project=None;self.dirty=False
    def open(self):
        if not self.discard_ok():return
        path=filedialog.askopenfilename(parent=self,filetypes=[('Progetti taglio circolare','*.vtcir'),('JSON','*.json')])
        if not path:return
        try:
            with open(path,encoding='utf-8') as f:data=json.load(f)
            self.load_values(data['inputs']);self.project=path;self.dirty=False
        except (OSError,ValueError,KeyError) as exc:messagebox.showerror('Apertura',str(exc),parent=self)
    def save(self,as_new=False):
        if not self.recalculate():return
        path=self.project if not as_new else None
        path=path or filedialog.asksaveasfilename(parent=self,defaultextension='.vtcir',filetypes=[('Progetti taglio circolare','*.vtcir')])
        if not path:return
        try:
            with open(path,'w',encoding='utf-8') as f:json.dump({'software':APP_NAME,'version':VERSIONE,'inputs':self.result['inputs']},f,ensure_ascii=False,indent=2)
            self.project=path;self.dirty=False
        except OSError as exc:messagebox.showerror('Salvataggio',str(exc),parent=self)
    def export_csv(self):
        if not self.recalculate():return
        path=filedialog.asksaveasfilename(parent=self,defaultextension='.csv',filetypes=[('Risultati CSV','*.csv')])
        if not path:return
        try:
            with open(path,'w',newline='',encoding='utf-8-sig') as f:
                writer=csv.writer(f,delimiter=';');writer.writerow(['Verifica','Grandezza','Valore','Unità'])
                for key,m in META.items():writer.writerow([m['sheet'],m['label'],fmt(self.result['values'][key]),m['unit']])
                from risultati_inscritta import ROWS
                if self.result.get('inscribed'):
                    for key,label,unit in ROWS:
                        if key in self.result['inscribed']:writer.writerow(['Sezione inscritta EC2',label,fmt(self.result['inscribed'][key]),unit])
                    writer.writerow(['Sezione inscritta EC2','Esito',self.result['inscribed']['status'],''])
                from mcft_iterativa import ROWS as MCFT_ROWS
                m=self.result['mcft']
                for key,label,unit in MCFT_ROWS:
                    if key in m:writer.writerow(['SMCFT iterativa',label,fmt(m[key]),unit])
                writer.writerow(['SMCFT iterativa','Ramo',m.get('branch',''),''])
                for name,ok in m['checks'].items():writer.writerow(['SMCFT iterativa',name,'VERIFICA SODDISFATTA' if ok else 'VERIFICA NON SODDISFATTA',''])
                writer.writerow(['SMCFT iterativa','Esito',m['status'],''])
                for title,key in [('Equilibrio N-M','equilibrium'),('Sezione inscritta EC2','inscribed')]:
                    q=self.result.get(key)
                    if q:
                        for name,ok in q.get('checks',{}).items():writer.writerow([title,name,'VERIFICA SODDISFATTA' if ok else 'VERIFICA NON SODDISFATTA',''])
                        writer.writerow([title,'Raffinamento convergente',str(q.get('converged',False)),''])
                writer.writerow(['Riepilogo','Stato',self.result['status'],''])
        except OSError as exc:messagebox.showerror('Esportazione',str(exc),parent=self)
    def report(self):
        if not self.recalculate():return
        path=filedialog.asksaveasfilename(parent=self,defaultextension='.docx',initialfile='Relazione taglio circolare.docx',filetypes=[('Relazione Word','*.docx')])
        if not path:return
        try:
            from relazione import esporta_relazione
            esporta_relazione(path,self.result)
            messagebox.showinfo('Relazione','Relazione di calcolo creata.',parent=self)
        except Exception as exc:messagebox.showerror('Relazione',str(exc),parent=self)
    def about(self):
        messagebox.showinfo(APP_NAME,APP_NAME+' v'+VERSIONE+'\n'+AUTORE+'\n\nNTC18, Circolare 2019, UNI EN 1992-1-1:2024 e documento ReLUIS/Occhiuzzi.\nLe stime di letteratura sono informative. EC8-3 segue UNI EN 1998-3:2005 Appendice A e richiede il confronto EC2:2004 assegnato.\nz = 0,9d è preliminare per EC2. In modalità Equilibrio N-M si controllano anche sezione inscritta e corde del modello EC2 con armatura trasversale. Ancoraggi e dettagli esecutivi restano esclusi. Consultare README.',parent=self)
    def close(self):
        if self.discard_ok():self.destroy()

def choose_construction():
    chooser=tk.Tk();chooser.title('Taglio circolare — Tipo di costruzione');chooser.geometry('520x210');chooser.resizable(False,False)
    value={'selected':None}
    ttk.Label(chooser,text='Seleziona il tipo di costruzione',font=('Segoe UI',13,'bold'),foreground=BLUE).pack(pady=25)
    row=ttk.Frame(chooser);row.pack(pady=12)
    def select(kind):value['selected']=kind;chooser.destroy()
    for kind in ('Nuovo','Esistente'):ttk.Button(row,text=kind,command=lambda k=kind:select(k)).pack(side='left',padx=12,ipadx=28,ipady=12)
    chooser.mainloop();return value['selected']

def main():
    abilita_alta_risoluzione()
    construction='Nuovo' if '--smoke-test' in sys.argv or '--self-test' in sys.argv else choose_construction()
    if construction is None:return
    if '--self-test' in sys.argv:
        from verifica_ui import run
        with open(sys.argv[sys.argv.index('--self-test')+1],'w',encoding='utf-8') as f:json.dump(run(),f,ensure_ascii=False,indent=2)
        return
    app=TaglioCircolareApp(construction)
    if '--smoke-test' in sys.argv:app.after(600,app.destroy)
    app.mainloop()
if __name__=='__main__' and '--verify-standard' in sys.argv:
    from verifica_standard import check
    check(sys.argv[sys.argv.index('--verify-standard')+1])
    sys.exit(0)
if __name__=='__main__':main()
