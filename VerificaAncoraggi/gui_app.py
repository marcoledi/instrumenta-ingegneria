"""Standalone Tk desktop interface. Runtime requires only Python standard library."""
from standard_comune import FixedInputPane,standardizza
import ctypes,csv,json,os,sys,tkinter as tk
from tkinter import ttk,filedialog,messagebox,font as tkfont
from campi import *
from calc_engine import calculate,InputError
import schema
from descrizioni import full_label,detail_text,input_caption,INPUT_BREVI
from pannello_esito import barre_esito,riga

BG='#f4f6f9';HEADER='#10233a';BLUE='#1a4d7a';OK='#0a7a2a';NO='#b30000'
def abilita_alta_risoluzione():
    if sys.platform!='win32':return
    try:ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID('MarcoFebbo.VerificaAncoraggi.1_4')
    except (AttributeError,OSError):pass
    try:
        f=ctypes.windll.user32.SetProcessDpiAwarenessContext;f.argtypes=[ctypes.c_void_p];f.restype=ctypes.c_bool
        if f(ctypes.c_void_p(-4)):return
    except Exception:pass
    try:ctypes.windll.shcore.SetProcessDpiAwareness(1)
    except Exception:
        try:ctypes.windll.user32.SetProcessDPIAware()
        except Exception:pass

class ScrollFrame(ttk.Frame):
    def __init__(self,parent):
        super().__init__(parent)
        self.canvas=tk.Canvas(self,background=BG,highlightthickness=0)
        bar=ttk.Scrollbar(self,orient='vertical',command=self.canvas.yview);self.scroll=bar
        self.canvas.configure(yscrollcommand=bar.set)
        self.inner=ttk.Frame(self.canvas,padding=6)
        self.win=self.canvas.create_window(0,0,window=self.inner,anchor='nw')
        self.canvas.pack(side='left',fill='both',expand=True);bar.pack(side='right',fill='y')
        self.inner.bind('<Configure>',lambda e:self.canvas.configure(scrollregion=self.canvas.bbox('all')))
        self.canvas.bind('<Configure>',lambda e:self.canvas.itemconfigure(self.win,width=e.width))

class AncoraggiApp(tk.Tk):
    def __init__(self):
        super().__init__()
        dpi=self.winfo_fpixels('1i');self.tk.call('tk','scaling',dpi/72)
        self.scale=max(1,dpi/96);self.vars={};self.entries={};self.output_vars={};self.result=None;self.project=None;self.timer=None;self.dirty=False;self.loading=True
        for name in ('TkDefaultFont','TkTextFont','TkMenuFont','TkHeadingFont'):
            tkfont.nametofont(name).configure(family='Segoe UI',size=10)
        self.title(APP_NAME+' v'+VERSIONE);self.geometry('1440x920');self.minsize(1100,740);self.configure(background=BG)
        try:self.iconbitmap(resource_path('assets','icona.ico'))
        except tk.TclError:pass
        size=64
        self.logo=tk.PhotoImage(file=resource_path('assets','logo_32.png'))
        style=ttk.Style(self);style.theme_use('clam')
        style.configure('.',font=('Segoe UI',10),background=BG)
        style.configure('TEntry',fieldbackground='white',foreground=HEADER,insertcolor=HEADER,selectbackground='#c8dcef',selectforeground=HEADER,borderwidth=1)
        style.map('TEntry',fieldbackground=[('disabled','#e6eaf0')],foreground=[('disabled','#596477')])
        style.configure('TCombobox',fieldbackground='white',foreground=HEADER,selectforeground=HEADER,selectbackground='#c8dcef',borderwidth=1)
        style.map('TCombobox',fieldbackground=[('readonly','white'),('disabled','#e6eaf0')],foreground=[('readonly',HEADER),('disabled','#596477')])
        style.configure('Treeview',rowheight=int(27*self.scale),font=('Segoe UI',10),background='white',fieldbackground='white',borderwidth=1)
        style.map('Treeview',background=[('selected','#d6e5f4')],foreground=[('selected',HEADER)])
        style.configure('Treeview.Heading',font=('Segoe UI',10,'bold'),background='#e5ebf2',borderwidth=1)
        style.configure('TLabelframe.Label',font=('Segoe UI',10,'bold'),foreground=BLUE)
        style.configure('TNotebook.Tab',padding=(5,6),font=('Segoe UI',9))
        self.build_menu();self.build_layout();self.bind('<MouseWheel>',self.wheel)
        self.bind('<F5>',lambda e:self.recalculate());self.bind('<Control-s>',lambda e:self.save());self.bind('<Control-o>',lambda e:self.open())
        self.protocol('WM_DELETE_WINDOW',self.close)
        self.loading=False;self.recalculate();self.update_idletasks()
        self.input_pages=self.scrolls
        from adattamento_monitor import AdattamentoAncoraggi
        self.monitor_adapter=AdattamentoAncoraggi(self)
        self.after_idle(self.set_window_icon)
        standardizza(self)

    def build_menu(self):
        menu=tk.Menu(self);file=tk.Menu(menu,tearoff=0)
        for label,cmd in [('Nuovo',self.new),('Apri…',self.open),('Salva',self.save),('Salva con nome…',lambda:self.save(True)),('Esporta risultati CSV…',self.export_csv),('Relazione di calcolo…',self.report)]:file.add_command(label=label,command=cmd)
        file.add_separator();file.add_command(label='Esci',command=self.close);menu.add_cascade(label='File',menu=file)
        calc=tk.Menu(menu,tearoff=0);calc.add_command(label='Calcola  F5',command=self.recalculate);calc.add_command(label='Ripristina esempio',command=self.new);menu.add_cascade(label='Calcolo',menu=calc)
        help=tk.Menu(menu,tearoff=0);help.add_command(label='Informazioni e campo di applicazione',command=self.about);menu.add_cascade(label='?',menu=help);self.configure(menu=menu)

    def build_layout(self):
        head=tk.Frame(self,background=HEADER,padx=12,pady=4);head.pack(fill='x')
        self.logo_label=tk.Label(head,image=self.logo,background=HEADER,bd=0);self.logo_label.pack(side='left',padx=(0,10))
        tk.Label(head,text=APP_NAME,background=HEADER,foreground='white',font=('Segoe UI Semibold',12)).pack(side='left')
        tk.Label(head,text='   |   '+AUTORE,background=HEADER,foreground='#c8d8ea',font=('Segoe UI',10,'italic')).pack(side='left')
        toolbar=ttk.Frame(self,padding=(10,7));toolbar.pack(fill='x')
        for text,cmd in [('Calcola',self.recalculate),('Apri',self.open),('Salva',self.save),('Esporta CSV',self.export_csv),('Relazione di calcolo',self.report)]:ttk.Button(toolbar,text=text,command=cmd).pack(side='left',padx=4)
        self.status=tk.StringVar()
        paned=FixedInputPane(self);self.main=paned;paned.pack(fill='both',expand=True,padx=10,pady=(0,5))
        left=ttk.Frame(paned);right=ttk.Frame(paned);paned.add(left,weight=0);paned.add(right,weight=1)
        self.left=left
        ttk.Label(left,text='DATI DI INPUT',font=('Segoe UI',12,'bold'),foreground=BLUE).pack(anchor='w',padx=8,pady=6)
        inputs=ttk.Notebook(left);self.input_notebook=inputs;inputs.pack(fill='both',expand=True)
        self.scrolls=[]
        for page in ('Dati','Armatura','Parametri'):
            sf=ScrollFrame(inputs);inputs.add(sf,text=page);self.scrolls.append(sf)
        for sheet,sections in SECTIONS.items():
            target=self.scrolls[0].inner if sheet=='Input' else self.scrolls[1].inner if sheet=='Input Armatura' else self.scrolls[2].inner
            for section in sections:
                rows=[k for k in section['rows'] if k in PUBLIC]
                if not rows:continue
                title=section['title'].strip()
                if sheet not in ('Input','Input Armatura'):
                    part=title.split('—')[-1].strip()
                    part=part.replace('ANCORAGGIO BARRE NELLA SOLETTA:','Barre:').replace('ROTTURA COMBINATA SFILAMENTO E ROTTURA CLS','Sfilamento combinato').replace('ARMATURA SUPPLEMENTARE PER SPLITTING','Armatura per splitting').replace('ARMATURA SUPPLEMENTARE A TAGLIO','Armatura a taglio').replace('CONO DI CALCESTRUZZO','Cono di calcestruzzo')
                    title=part.capitalize()
                box=ttk.LabelFrame(target,text=title,padding=(7,6));box.pack(fill='x',pady=5);box.columnconfigure(0,weight=1)
                for row,key in enumerate(rows):
                    if PUBLIC[key] not in self.entries:self.add_input(box,row,PUBLIC[key],input_caption(PUBLIC[key],key,META),META[key]['unit'])
        ordinary=ttk.LabelFrame(self.scrolls[1].inner,text='Staffe ordinarie del cordolo - Solo schema',padding=7);ordinary.pack(fill='x',pady=5);ordinary.columnconfigure(0,weight=1)
        for i,(key,label,unit) in enumerate([('staffe_ordinarie','Staffe ordinarie - Presenza','−'),('passo_staffe_ordinarie','s,ord - Passo staffe ordinarie','mm')]):self.add_input(ordinary,i,key,label,unit)
        existing=ttk.LabelFrame(self.scrolls[0].inner,text='Cordolo esistente sotto il nuovo',padding=7);existing.pack(fill='x',pady=5);existing.columnconfigure(0,weight=1)
        for i,(key,label,unit) in enumerate([('cordolo_esistente','Cordolo esistente - Presenza','−'),('h_esistente','h,es - Spessore strato esistente','mm'),('fck_esistente','fck,es - Resistenza cls esistente','MPa'),('aderenza_esistente','τ,es - Aderenza nel cls esistente','MPa')]):self.add_input(existing,i,key,label,unit)
        box=ttk.LabelFrame(self.scrolls[2].inner,text='Valori ETA aggiuntivi',padding=7);box.pack(fill='x',pady=5);box.columnconfigure(0,weight=1)
        for i,key in enumerate(('ccr_sp','hmin_sp','k11')):self.add_input(box,i,key,INPUT_BREVI[key],'mm' if key!='k11' else '−')
        box=ttk.LabelFrame(self.scrolls[2].inner,text='Calcestruzzo fessurato - solo con Esenzione 2 dello splitting',padding=7);box.pack(fill='x',pady=5);box.columnconfigure(0,weight=1)
        for i,(key,unit) in enumerate((('kcr_N','−'),('tau_Rk_cr','MPa'))):self.add_input(box,i,key,input_label(key),unit)
        self.notebook=ttk.Notebook(right);self.notebook.pack(fill='both',expand=True)
        self.canvases=[];self.trees={}
        frame=ttk.Frame(self.notebook);self.notebook.add(frame,text='Schema ancoraggi')
        canvas=tk.Canvas(frame,background='white',highlightthickness=0);canvas.pack(fill='both',expand=True);self.canvases.append((canvas,False));canvas.bind('<Configure>',lambda e:self.redraw());schema.install_resizers(canvas,self.redraw)
        derived=ttk.Frame(self.notebook);self.notebook.add(derived,text='Derivate');self.trees['Input']=self.make_tree(derived)
        for sheet in ('Verifiche Trazione','Verifiche Taglio'):
            frame=ttk.Frame(self.notebook);self.notebook.add(frame,text=sheet.replace('Verifiche ','').replace('Sostitutive ','Arm. '))
            self.trees[sheet]=self.make_tree(frame)
        frame=ttk.Frame(self.notebook);self.notebook.add(frame,text='Schema armatura')
        canvas=tk.Canvas(frame,background='white',highlightthickness=0);canvas.pack(fill='both',expand=True);self.canvases.append((canvas,True));canvas.bind('<Configure>',lambda e:self.redraw());schema.install_resizers(canvas,self.redraw)
        for sheet in ('Sostitutive Trazione','Sostitutive Taglio'):
            frame=ttk.Frame(self.notebook);self.notebook.add(frame,text=sheet.replace('Sostitutive ','Arm. '));self.trees[sheet]=self.make_tree(frame)
        frame=ttk.Frame(self.notebook);self.notebook.add(frame,text='Interazione');self.intertree=self.make_tree(frame)
        self.esito=barre_esito(frame,'Sfruttamento delle verifiche — EN 1992-4:2018',padx=8,pady=8)  # barre in cima alla scheda Interazione
        self.detail=tk.StringVar(value='Seleziona una grandezza per visualizzarne la descrizione.')
        self.detail_label=ttk.Label(right,textvariable=self.detail,wraplength=850,foreground=BLUE,padding=(8,8));self.detail_label.pack(fill='x');right.bind('<Configure>',lambda e:self.detail_label.configure(wraplength=max(200,e.width-24)))
        self.warning=tk.StringVar()
        self.after_idle(self.fit_inputs)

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
      icon=user.LoadImageW(None,resource_path('assets','icona.ico'),1,user.GetSystemMetrics(cx),user.GetSystemMetrics(cy),0x10)
      if icon:user.SendMessageW(hwnd,0x80,kind,icon);self.native_icons.append(icon)

    def uniform_input_widths(self):
        f=tkfont.Font(root=self,font=('Segoe UI',10))
        width=max(round(110*self.scale),max(f.measure(str(v)) for choices in CHOICES.values() for v in choices)+round(34*self.scale))
        for entry in self.entries.values():
            entry.configure(width=1)
            entry.master.columnconfigure(1,minsize=width,weight=0)
    def size_result_columns(self,tree):
        scale=self.scale;value=round(92*scale);unit=round(58*scale)
        rest=max(0,tree.winfo_width()-value-unit-4)
        tree.column('value',width=value,minwidth=value,stretch=False)
        tree.column('unit',width=unit,minwidth=unit,stretch=False)
        tree.column('#0',width=max(round(350*scale),round(rest*.66)),minwidth=round(250*scale),stretch=True)
        tree.column('status',width=max(round(220*scale),round(rest*.34)),minwidth=round(180*scale),stretch=True)
    def fit_inputs(self):
        self.uniform_input_widths()
        self.update_idletasks()
        width=max(sf.inner.winfo_reqwidth()+sf.scroll.winfo_reqwidth() for sf in self.scrolls)+12
        for sf in self.scrolls:sf.canvas.configure(width=width-sf.scroll.winfo_reqwidth())
        self.main.sashpos(0,width)

    def add_input(self,parent,row,key,label,unit):
        ttk.Label(parent,text=label).grid(row=row,column=0,sticky='w',padx=(0,8),pady=4)
        var=tk.StringVar(value=str(DEFAULT_INPUTS[key]).replace('.',','));self.vars[key]=var
        widget=ttk.Combobox(parent,textvariable=var,values=CHOICES[key],state='readonly',width=12) if key in CHOICES else tk.Entry(parent,textvariable=var,width=10,font=('Segoe UI',10),bg='white',fg=HEADER,insertbackground=HEADER,insertwidth=2,bd=0,relief='flat',highlightthickness=1,highlightbackground='#a6a6a6',highlightcolor='#a6a6a6',selectbackground='#c8dcef',selectforeground=HEADER,disabledbackground='#e6eaf0',disabledforeground='#596477',exportselection=False)
        widget.grid(row=row,column=1,sticky='ew',pady=2,ipady=2 if key not in CHOICES else 0);self.entries[key]=widget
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
        # Righe più distinguibili: fasce alternate più marcate (riprese da capo in ogni gruppo),
        # titoli dei gruppi su fondo scuro in grassetto, esiti in grassetto colorato.
        STRIPE='#dce6f1'
        for tag,color in [('ok',OK),('no',NO),('na','#6f7782')]:tree.tag_configure(tag,foreground=color,font=('Segoe UI',10,'bold'))
        tree.tag_configure('section',foreground='white',background=BLUE,font=('Segoe UI',10,'bold'))
        tree.tag_configure('stripe',background=STRIPE)
        # Tk 9: fasce alternate native (compatibili con i tag in grassetto); con Tk 8.6 fasce manuali.
        try:ttk.Style(self).configure('Treeview',stripedbackground=STRIPE);tree.configure(striped=True);tree.native_stripes=True
        except tk.TclError:tree.native_stripes=False
        tree.bind('<Configure>',lambda e:self.size_result_columns(tree))
        tree.bind('<<TreeviewSelect>>',self.selection)
        tree.alternate=lambda t=tree:self.alternate_rows(t)
        return tree

    @staticmethod
    def alternate_rows(tree):
        if getattr(tree,'native_stripes',False):return
        for i,item in enumerate(tree.get_children()):
            tags=tuple(t for t in tree.item(item,'tags') if t and t!='stripe')
            tree.item(item,tags=(tags+('stripe',)) if i%2 and 'section' not in tags else tags)

    def selection(self,event):
        selected=event.widget.selection()
        if selected:
            key=selected[0]
            if key in META:self.detail.set(detail_text(key,META))
            elif key in getattr(self,'extra_details',{}):self.detail.set(self.extra_details[key])
            else:self.detail.set(event.widget.item(key,'text'))

    def wheel(self,event):
        widget=event.widget
        for sf in self.scrolls:
            if str(widget).startswith(str(sf)):
                sf.canvas.yview_scroll(-int(event.delta/120),'units');return 'break'

    def changed(self,*args):
        if self.loading:return
        self.dirty=True
        if self.timer:self.after_cancel(self.timer)
        self.timer=self.after(450,self.recalculate)

    def read_inputs(self):return {k:v.get() for k,v in self.vars.items()}
    def recalculate(self):
        self.timer=None
        try:self.result=calculate(self.read_inputs())
        except InputError as exc:
            self.result=None;self.status.set('INPUT DA CONTROLLARE');self.warning.set(str(exc));self.clear_results();self.detail.set('Dati da controllare: '+str(exc));return False
        self.status.set(self.result['status']);self.warning.set('  '.join(self.result['warnings']))
        self.update_enabled();self.populate();self.redraw();return True

    def update_enabled(self):
        p=self.result['inputs']
        self.vars['s5_k10'].set('0,5') if self.vars['s5_k10'].get()!='0,5' else None
        self.entries['s5_k10'].configure(state='disabled')
        self.entries['passo_staffe_ordinarie'].configure(state='normal' if p['staffe_ordinarie']=='SI' else 'disabled')
        for key in ('h_esistente','fck_esistente','aderenza_esistente'):self.entries[key].configure(state='normal' if p['cordolo_esistente']=='SI' else 'disabled')
        for key,enabled in [('s2_la___braccio_di_leva',p['s2_Taglio_con_braccio_di_leva']=='SI'),('s2_M0Rk_s',p['s2_Taglio_con_braccio_di_leva']=='SI'),('s2_M',p['s2_Taglio_con_braccio_di_leva']=='SI'),('s2_tgrout',p['s2_Correzione_grout__7_36']=='SI'),('sy',p['n2']>0),('kcr_N',p['s1_Esenzione_2___armatura_e_fessurazione__7_2_1_7_2_b_2']=='SI'),('tau_Rk_cr',p['s1_Esenzione_2___armatura_e_fessurazione__7_2_1_7_2_b_2']=='SI')]:self.entries[key].configure(state='normal' if enabled else 'disabled')

    def clear_results(self):
        for tree in list(self.trees.values())+[self.intertree]:tree.delete(*tree.get_children())
        for canvas,_ in self.canvases:canvas.delete('all')
        self.esito.svuota()
    def outcome_rows(self):
        """Righe del riquadro Esito: meccanismi base, armature supplementari attive e interazione."""
        r=self.result;g=r['get'];rows=[]
        def stato(label,act,res,unit,status,dec=2,sost=None):
            if sost=='SOSTITUITA DA ARMATURA VERIFICATA':rows.append(riga(label,act,res,unit,dec,stato='SOSTITUITO'));return
            if status in ('SODDISFATTA','NON SODDISFATTA'):rows.append(riga(label,act,res,unit,dec,ok=status=='SODDISFATTA',eta=act/res if res else float('inf')))
            else:rows.append(riga(label,act,res,unit,dec,stato=status))
        sost={'Cono di calcestruzzo':g('s4_B17'),'Splitting':g('s4_B30')}
        for c in r['summary']:stato(c['name'],c['action'],c['resistance'],'kN',c['status'],sost=sost.get(c['name']))
        if g('s0_B15')=='SI':
            stato('Arm. trazione — acciaio',g('s4_B14'),g('s4_B10'),'kN','SODDISFATTA' if g('s4_B14')<=g('s4_B10') else 'NON SODDISFATTA')
            stato('Arm. trazione — ancoraggio',g('s4_B14'),g('s4_B13'),'kN','SODDISFATTA' if g('s4_B14')<=g('s4_B13') else 'NON SODDISFATTA')
            stato('Barre nella soletta — acciaio',g('s4_B36'),g('s4_B39'),'kN',g('s4_B41'))
            stato('Barre nella soletta — cono',g('s4_B57'),g('s4_B56'),'kN',g('s4_B59'))
            stato('Barre nella soletta — sfilamento',g('s4_B80'),g('s4_B79'),'kN',g('s4_B82'))
            if g('s4_B29') not in ('NON ATTIVA',''):stato('Arm. splitting — As,re per direzione',g('s4_B27'),g('s4_B25'),'mm²',g('s4_B29'),dec=0)
        if g('s5_B4')=='SI':stato('Arm. taglio — VEd,g',g('s5_B12'),min(g('s5_B10'),g('s5_B11')),'kN',g('s5_B14'))
        i=r['interaction']
        rows.append(riga('ηN,c — utilizzo operativo a trazione',i['etaN'],1.0,'—',3))
        rows.append(riga('ηV,c — utilizzo operativo a taglio',i['etaV'],1.0,'—',3))
        if r['inputs']['s2_Taglio_con_braccio_di_leva']=='SI':rows.append(riga('Interazione acciaio (7.54)',i['steel'],1.0,'—',3,stato='NON RICHIESTA'))
        else:rows.append(riga('Interazione acciaio (7.54)',i['steel'],1.0,'—',3))
        one=(g('s0_B15')=='SI')!=(g('s5_B4')=='SI')
        if one:rows.append(riga('Interazione calcestruzzo (7.57)',i['concrete'],1.0,'—',3))
        else:rows.append(riga('Interazione calcestruzzo (7.55) oppure (7.56)',min(i['concrete'],i['linear']),1.0,'—',3))
        return rows
    def populate(self):
        self.clear_results();values=self.result['values']
        for sheet,tree in self.trees.items():
            for i,section in enumerate(SECTIONS[sheet]):
                keys=[k for k in section['rows'] if sheet!='Input' or k not in PUBLIC]
                if not keys:continue
                tree.insert('', 'end',iid=f'{sheet}_{i}',text=section['title'],tags=('section',))
                for key in keys:
                    m=META[key];value=values[key];isstatus=isinstance(value,str) and any(x in value for x in ('SODDISFATTA','RICHIESTA','MANCANTI','ATTIVA','SOSTITUITA','PRESENTE','NECESSARIA'))
                    tag='no' if isinstance(value,str) and ('NON SODDISFATTA' in value or 'MANCANTI' in value or 'NECESSARIA' in value) else 'ok' if isinstance(value,str) and ('SODDISFATTA' in value or 'SOSTITUITA' in value) else 'na' if isstatus else ''
                    tree.insert('','end',iid=key,text=full_label(key,META),values=('' if isstatus else fmt(value),m['unit'],fmt(value) if isstatus else ''),tags=(tag,))
            if sheet=='Input':
                for key,value in [('Lx',self.result['geometry']['Lx']),('Ly',self.result['geometry']['Ly'])]:tree.insert('','end',iid=key,text=key+' - Dimensione del supporto',values=(fmt(value),'mm',''))
        support=self.result['support']
        tree=self.trees['Input']
        for key,label,value,unit in [('h_total','h,tot - Spessore totale di calcolo',support['h_total'],'mm'),('fck_calc','fck,calc - Resistenza cls adottata',support['fck'],'MPa'),('bond_calc','τRk,re,calc - Aderenza caratteristica barre adottata',support['bond'],'MPa'),('tau_calc','τRk,calc - Aderenza ancoranti adottata',support['tau'],'MPa')]:tree.insert('','end',iid=key,text=label,values=(fmt(value),unit,''))
        inter=self.result['interaction']
        self.extra_details={}
        explanations={
            'etaN':'Massimo rapporto operativo a trazione fra le verifiche rilevanti. L’armatura verificata sostituisce solo i meccanismi previsti dal modello. Limite 1.',
            'etaV':'Massimo rapporto operativo a taglio fra pry out, bordo o armatura verificata. Limite 1.',
            'steel':'Somma dei quadrati degli utilizzi dell’acciaio a trazione e a taglio, formula 7.54. Limite 1. Con braccio di leva l’interazione è già compresa nella resistenza a taglio.',
            'concrete':'Somma degli utilizzi operativi elevati a 1,5; se è attiva una sola armatura supplementare usa l’esponente k11 ETA, formula 7.57. Limite 1.',
            'linear':'Massimo fra ηN,c, ηV,c e (ηN,c + ηV,c)/1,2, Formula (7.56). Limite 1. Basta che sia soddisfatta la (7.55) oppure la (7.56), EN 1992-4 Tab. 7.3.',
            'overall':'Esito dell’insieme delle verifiche operative e dell’interazione. Un singolo controllo soddisfatto non implica che l’ancoraggio complessivo sia verificato.'}
        for label,key in [('ηN,c - Utilizzo operativo a trazione','etaN'),('ηV,c - Utilizzo operativo a taglio','etaV'),('ηNV,s - Interazione nell’acciaio','steel'),('ηNV,c - Interazione nel calcestruzzo e aderenza','concrete'),('ηNV,lin - Controllo lineare conservativo','linear')]:
            value=inter[key];status='NON RICHIESTA' if key=='steel' and self.result['inputs']['s2_Taglio_con_braccio_di_leva']=='SI' else 'SODDISFATTA' if value<=1 else 'NON SODDISFATTA'
            iid='inter_'+key;self.intertree.insert('','end',iid=iid,text=label,values=(fmt(value),'−',status),tags=('ok' if value<=1 else 'no',));self.extra_details[iid]=label+'. '+explanations[key]
        self.intertree.insert('','end',iid='inter_overall',text='Esito complessivo',values=('','',self.result['status']),tags=('ok' if self.result['status']=='VERIFICA SODDISFATTA' else 'no',));self.extra_details['inter_overall']=explanations['overall']
        self.intertree.insert('','end',iid='inter_criterion',text='Criterio - (7.55) oppure (7.56); (7.57) con armatura per una sola azione',values=('','', 'EN 1992-4 Tab. 7.3'))
        self.extra_details['inter_criterion']=explanations['linear']
        self.esito.mostra(self.outcome_rows(),ok=self.result['status']=='VERIFICA SODDISFATTA')
        for tree in list(self.trees.values())+[self.intertree]:tree.alternate()
        self.extra_details.update(h_total='h,tot - Spessore totale di calcolo. Con cordolo esistente presente somma lo spessore nuovo e quello esistente.',fck_calc='fck,calc - Resistenza cilindrica caratteristica adottata. Con strato esistente usa il minore dei due valori sull’intero supporto omogeneizzato.',bond_calc='fbd,calc - Aderenza supplementare adottata. Minimo delle aderenze quando è presente lo strato esistente.',tau_calc='τRk,calc - Aderenza degli ancoranti adottata. Minimo tra valore dell’ancorante e quello nel calcestruzzo esistente.',Lx='Lx - Lunghezza del supporto lungo x.',Ly='Ly - Larghezza del supporto lungo y.')
    def redraw(self):
        for canvas,reinforcement in self.canvases:schema.draw(canvas,self.result,reinforcement,scale=self.scale)

    def load_values(self,data):
        calculate(data) # validate before replacing the current document
        self.loading=True
        try:
            for key,var in self.vars.items():var.set(str(0.5 if key=='s5_k10' else data.get(key,DEFAULT_INPUTS[key])).replace('.',','))
        finally:self.loading=False
        self.recalculate()
    def discard_ok(self):return not self.dirty or messagebox.askyesno('Dati modificati','Continuare senza salvare le modifiche?',parent=self)
    def new(self):
        if not self.discard_ok():return
        self.load_values(DEFAULT_INPUTS);self.project=None;self.dirty=False
    def open(self):
        if not self.discard_ok():return
        path=filedialog.askopenfilename(parent=self,filetypes=[('Progetti ancoraggi','*.vanc'),('JSON','*.json')])
        if not path:return
        try:
            with open(path,encoding='utf-8') as f:data=json.load(f)
            self.load_values(data['inputs']);self.project=path;self.dirty=False
        except (OSError,ValueError,KeyError) as exc:messagebox.showerror('Apertura',str(exc),parent=self)
    def save(self,as_new=False):
        if not self.recalculate():return
        path=self.project if not as_new else None
        path=path or filedialog.asksaveasfilename(parent=self,defaultextension='.vanc',filetypes=[('Progetti ancoraggi','*.vanc')])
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
                for key,m in META.items():writer.writerow([m['sheet'],full_label(key,META),fmt(self.result['values'][key]),m['unit']])
                for key,value in self.result['support'].items():writer.writerow(['Supporto',key,fmt(value),''])
                for key in ('cordolo_esistente','h_esistente','fck_esistente','aderenza_esistente'):writer.writerow(['Dati cordolo',key,fmt(self.result['inputs'][key]),''])
                writer.writerow(['Interazione','Esito complessivo',self.result['status'],''])
        except OSError as exc:messagebox.showerror('Esportazione',str(exc),parent=self)
    def report(self):
        if not self.recalculate():return
        path=filedialog.asksaveasfilename(parent=self,defaultextension='.docx',initialfile='Relazione ancoraggi.docx',filetypes=[('Relazione Word','*.docx')])
        if not path:return
        try:
            from relazione import esporta_relazione
            esporta_relazione(path,self.result)
            messagebox.showinfo('Relazione','Relazione di calcolo creata.',parent=self)
        except Exception as exc:messagebox.showerror('Relazione',str(exc),parent=self)
    def about(self):
        messagebox.showinfo(APP_NAME,APP_NAME+' v'+VERSIONE+'\n'+AUTORE+'\n\n'+ '\n\n'.join(self.result['notes'] if self.result else ['Modello per ancoranti chimici in calcestruzzo non fessurato.'])+'\n\nValori ETA e dettagli dell’armatura da verificare per il prodotto impiegato. Consultare il manuale incluso.',parent=self)
    def close(self):
        if self.discard_ok():self.destroy()

def main():
    abilita_alta_risoluzione()
    if len(sys.argv)>2 and sys.argv[1]=='--self-test':
        from verifica_programma import run
        output=run(gui=True)
        from verifica_v11 import run as run_new
        output.update(run_new(gui=True))
        from verifica_v12 import run as run_latest
        output.update(run_latest(gui=True))
        with open(sys.argv[2],'w',encoding='utf-8') as f:json.dump(output,f,ensure_ascii=False,indent=2)
        return
    AncoraggiApp().mainloop()
if __name__=='__main__' and '--verify-standard' in sys.argv:
    from verifica_standard import check
    check(sys.argv[sys.argv.index('--verify-standard')+1])
    sys.exit(0)
if __name__=='__main__':main()
