from standard_comune import FixedInputPane,standardizza
# -*- coding: utf-8 -*-
"""Verifica di mensole tozze in c.a. con modello tirante-puntone (NTC 2018 §4.1.2.3.7, EC2 J.3)."""
import json, math, os, sys, tkinter as tk
from tkinter import ttk, messagebox, filedialog
from schemi import draw_elevation, draw_section
from calc_engine import calculate, DEFAULT_INPUTS, InputError, FORME, COEFFICIENTI, TIPI_STAFFE
from versione_standard import VERSIONE

BG='#f4f6f9'; HEADER='#10233a'; ACCENT='#1a4d7a'; OK='#0a7a2a'; NO='#b30000'
AUTORE='Ing. Febbo Marco'
ESTENSIONE='.vmen'
COMBO={'forma':FORME,'coeff':COEFFICIENTI,'tipo_staffe':TIPI_STAFFE}
INTERI=('n_t','n_st','bracci')

def resource_path(*parts):
    base=getattr(sys,'_MEIPASS',None) or os.path.dirname(os.path.abspath(__file__))
    return os.path.join(base,*parts)

def fmt(v,dec=3):
    if v is None: return 'N/A'
    if isinstance(v,bool): return 'SI' if v else 'NO'
    if isinstance(v,float) and not math.isfinite(v): return 'N/A'
    return f'{v:,.{dec}f}'.replace(',','X').replace('.',',').replace('X','.')

def parse(s): return float(str(s).strip().replace(' ','').replace(',','.'))

def enable_dpi():
    try:
        import ctypes
        ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID('Marco.VerificaMensoleTozze.1')
    except (AttributeError,OSError):pass
    try:
        import ctypes
        fn=ctypes.windll.user32.SetProcessDpiAwarenessContext
        fn.argtypes=[ctypes.c_void_p]; fn.restype=ctypes.c_bool
        if fn(ctypes.c_void_p(-4)): return
    except Exception: pass
    try:
        import ctypes
        ctypes.windll.shcore.SetProcessDpiAwareness(1)
    except Exception: pass

def add_logo(window, head):
    window._logo=tk.PhotoImage(file=resource_path('assets','logo.png'))
    tk.Label(head,image=window._logo,bg=HEADER).pack(side='left',padx=(0,12))
    try: window.iconbitmap(resource_path('assets','icona.ico'))
    except tk.TclError: pass

INPUTS=[
 ('GEOMETRIA',[('forma','Forma della mensola','-'),('b','b — larghezza mensola','mm'),('hc','hc — altezza al filo pilastro','mm'),('hb','hb — altezza al bordo libero','mm'),('L','L — sbalzo','mm'),('L1','L1 — tratto ad altezza piena (smusso)','mm'),('ac','ac — distanza carico-pilastro','mm'),('lc','lc — lunghezza piastra di carico','mm'),('bc','bc — larghezza piastra di carico','mm'),('s','s — quota di HEd sopra estradosso','mm'),('d1',"d′ — baricentro tirante da estradosso",'mm')]),
 ('AZIONI DI PROGETTO',[('VEd','VEd — carico verticale','kN'),('HEd','HEd — azione orizzontale (+ trazione)','kN')]),
 ('MATERIALI',[('fck','fck — resistenza cls','MPa'),('alpha_cc','αcc','-'),('gamma_c','γc','-'),('fyk','fyk — resistenza acciaio','MPa'),('gamma_s','γs','-'),('coeff','Coefficienti ν, ν′','-')]),
 ('ARMATURE',[('n_t','n barre del tirante','-'),('phi_t','ϕ barre del tirante','mm'),('tipo_staffe','Tipo di staffe','-'),('n_st','n staffe','-'),('phi_st','ϕ staffe','mm'),('bracci','n bracci per staffa','-')]),
]

class MensoleApp(tk.Tk):
    def __init__(self):
        super().__init__(); self.vars={}; self.entries={}; self.scale=1.; self.res=None; self._pending=None; self._loading=True
        self.title('Verifica mensole tozze in c.a.'); self.geometry('1440x880'); self.minsize(1040,680); self.configure(bg=BG)
        self.tk.call('tk','scaling',self.winfo_fpixels('1i')/72)
        self.option_add('*Font',('Segoe UI',10))
        style=ttk.Style(self); style.theme_use('clam'); style.configure('.',font=('Segoe UI',10),background=BG); style.configure('TFrame',background=BG); style.configure('TLabel',background=BG); style.configure('TLabelframe',background=BG); style.configure('TLabelframe.Label',background=BG,foreground=ACCENT)
        self._build_menu(); self._build(); self.load_defaults()
        from adattamento_monitor import MonitorAdapter
        self.monitor_adapter=MonitorAdapter(self)
        standardizza(self)
    def _build_menu(self):
        menubar=tk.Menu(self)
        mf=tk.Menu(menubar,tearoff=0); mf.add_command(label='Apri dati...',command=self.open); mf.add_command(label='Salva dati...',command=self.save); mf.add_command(label='Relazione Word...',command=self.report); mf.add_separator(); mf.add_command(label='Esci',command=self.destroy); menubar.add_cascade(label='File',menu=mf)
        mc=tk.Menu(menubar,tearoff=0); mc.add_command(label='Calcola',command=self.recalc); menubar.add_cascade(label='Calcolo',menu=mc)
        mh=tk.Menu(menubar,tearoff=0); mh.add_command(label='Informazioni',command=lambda:messagebox.showinfo('Informazioni','Verifica mensole tozze in c.a.\nVersione '+VERSIONE+'\n\n'+AUTORE,parent=self)); menubar.add_cascade(label='?',menu=mh)
        self.configure(menu=menubar)
    def _build(self):
        head=tk.Frame(self,bg=HEADER,padx=12,pady=4); head.pack(fill='x')
        add_logo(self,head)
        tk.Label(head,text='Verifica mensole tozze in c.a.',bg=HEADER,fg='white',font=('Segoe UI Semibold',12)).pack(side='left')
        tk.Label(head,text='   |   NTC 2018 §4.1.2.3.7 · EC2 App. J.3   |   '+AUTORE,bg=HEADER,fg='#c8d8ea',font=('Segoe UI',10,'italic')).pack(side='left')
        bar=ttk.Frame(self,padding=(10,7)); bar.pack(fill='x')
        ttk.Button(bar,text='Calcola',command=self.recalc).pack(side='left',padx=(0,8))
        ttk.Button(bar,text='Salva dati',command=self.save).pack(side='left',padx=(0,8))
        ttk.Button(bar,text='Apri dati',command=self.open).pack(side='left',padx=(0,8))
        ttk.Button(bar,text='Relazione Word',command=self.report).pack(side='left')
        pane=FixedInputPane(self);self.input_pane=pane; pane.pack(fill='both',expand=True,padx=10,pady=(0,8))
        lf=ttk.Frame(pane); rf=ttk.Frame(pane); pane.add(lf,weight=0); pane.add(rf,weight=1)
        canv=tk.Canvas(lf,bg=BG,width=535,highlightthickness=0);self.input_canvas=canv; sb=ttk.Scrollbar(lf,orient='vertical',command=canv.yview)
        inner=ttk.Frame(canv,padding=6); win=canv.create_window((0,0),window=inner,anchor='nw'); canv.configure(yscrollcommand=sb.set)
        inner.bind('<Configure>',lambda e:canv.configure(scrollregion=canv.bbox('all'))); canv.bind('<Configure>',lambda e:canv.itemconfigure(win,width=e.width))
        canv.pack(side='left',fill='both',expand=True); sb.pack(side='right',fill='y'); self._inputs(inner)
        self.nb=ttk.Notebook(rf); self.nb.pack(fill='both',expand=True)
        self._geometry_tab(); self._results_tab()
        self.status=tk.StringVar(value='Pronto'); ttk.Label(self,textvariable=self.status,relief='sunken',anchor='w',padding=(8,3)).pack(fill='x')
        self.bind('<F5>',lambda e:self.recalc())
        self.bind('<MouseWheel>',self.scroll_inputs)
    def scroll_inputs(self,event):
        widget=self.winfo_containing(event.x_root,event.y_root)
        while widget:
            if widget is self.input_canvas or widget is getattr(self,'results_canvas',None):
                widget.yview_scroll(-int(event.delta/120),'units');return 'break'
            widget=getattr(widget,'master',None)
    def _entry(self,p,row,key,label,unit):
        ttk.Label(p,text=label).grid(row=row,column=0,sticky='w',padx=(3,4),pady=2)
        v=tk.StringVar()
        if key in COMBO:
            w=ttk.Combobox(p,textvariable=v,values=list(COMBO[key]),state='readonly',width=1)
        else:
            w=tk.Entry(p,textvariable=v,width=1,justify='left',font=('Segoe UI',10),relief='flat',bd=0,highlightthickness=1,highlightbackground='#a6a6a6',highlightcolor=ACCENT,selectbackground='#c8def4',selectforeground='#10233a',disabledbackground='#e4e8ee',disabledforeground='#8a94a3')
        p.columnconfigure(1,minsize=115);w.grid(row=row,column=1,sticky='ew',pady=2); ttk.Label(p,text=unit,width=7).grid(row=row,column=2,sticky='w',padx=(6,0)); self.vars[key]=v;self.entries[key]=w; v.trace_add('write',self._edited)
    def _section(self,p,row,text): ttk.Label(p,text=text,foreground=ACCENT,font=('Segoe UI',10,'bold')).grid(row=row,column=0,columnspan=3,sticky='w',pady=(10,4))
    def _inputs(self,p):
        r=0
        for title,fields in INPUTS:
            self._section(p,r,title); r+=1
            for x in fields: self._entry(p,r,*x); r+=1
        p.columnconfigure(0,weight=1)
    def _geometry_tab(self):
        tab=ttk.Frame(self.nb,padding=10); self.nb.add(tab,text='Geometria e traliccio')
        wrap=ttk.Frame(tab); wrap.pack(fill='both',expand=True); wrap.columnconfigure(0,weight=3,uniform='schemi'); wrap.columnconfigure(1,weight=2,uniform='schemi'); wrap.rowconfigure(0,weight=1)
        b1=ttk.Labelframe(wrap,text='Prospetto',padding=8); b2=ttk.Labelframe(wrap,text='Sezione',padding=8); b1.grid(row=0,column=0,sticky='nsew',padx=(0,5)); b2.grid(row=0,column=1,sticky='nsew',padx=(5,0))
        self.elev=tk.Canvas(b1,bg='white',highlightthickness=1,highlightbackground='#c7ccd4'); self.sec=tk.Canvas(b2,bg='white',highlightthickness=1,highlightbackground='#c7ccd4'); self.elev.pack(fill='both',expand=True); self.sec.pack(fill='both',expand=True)
        self.elev.bind('<Configure>',lambda e:self.draw()); self.sec.bind('<Configure>',lambda e:self.draw())
    def _results_tab(self):
        outer=ttk.Frame(self.nb); self.nb.add(outer,text='Risultati')
        canv=tk.Canvas(outer,bg=BG,highlightthickness=0); sb=ttk.Scrollbar(outer,orient='vertical',command=canv.yview)
        tab=ttk.Frame(canv,padding=10); win=canv.create_window((0,0),window=tab,anchor='nw'); canv.configure(yscrollcommand=sb.set)
        tab.bind('<Configure>',lambda e:canv.configure(scrollregion=canv.bbox('all'))); canv.bind('<Configure>',lambda e:canv.itemconfigure(win,width=e.width))
        canv.pack(side='left',fill='both',expand=True); sb.pack(side='right',fill='y')
        self.outcome=ttk.Label(tab,text='-',font=('Segoe UI',13,'bold')); self.outcome.pack(anchor='w',pady=(0,2))
        self.governa=ttk.Label(tab,text='-',font=('Segoe UI',10,'italic')); self.governa.pack(anchor='w',pady=(0,8))
        box=ttk.Labelframe(tab,text='Verifiche — sfruttamento',padding=10); box.pack(fill='x')
        for j,t in enumerate(['Verifica','Sollecitazione','Resistenza','Unità','Sfruttamento','','Esito']):
            ttk.Label(box,text=t,font=('Segoe UI',10,'bold')).grid(row=0,column=j,sticky='w' if j in (0,3,6) else 'e',padx=(0 if j==0 else 12,0),pady=(0,4))
        self.rows=[]
        for i in range(8):    # 7 verifiche di resistenza + gerarchia delle resistenze (NTC §4.1.2.3.7)
            labels=[ttk.Label(box,text='-',anchor='w' if j in (0,3,6) else 'e') for j in range(5)]
            for j,l in enumerate(labels): l.grid(row=i+1,column=j,sticky='w' if j in (0,3) else 'e',padx=(0 if j==0 else 12,0),pady=2)
            bar=tk.Canvas(box,width=130,height=12,bg='white',highlightthickness=1,highlightbackground='#c7ccd4'); bar.grid(row=i+1,column=5,padx=(10,0))
            esito=ttk.Label(box,text='-',font=('Segoe UI',10,'bold')); esito.grid(row=i+1,column=6,sticky='w',padx=(12,0))
            self.rows.append((labels,bar,esito))
        self.notes=ttk.Label(tab,text='',foreground=NO,wraplength=760,justify='left'); self.notes.pack(anchor='w',pady=(8,0))
        grid=ttk.Frame(tab); grid.pack(fill='x',pady=(8,0)); grid.columnconfigure((0,1),weight=1)
        self.labels={}
        groups=[('Materiali e traliccio',[('fcd','fcd','MPa'),('fyd','fyd','MPa'),('nu1',"ν′ — nodi",'-'),('nu','ν — puntone','-'),('a5','a5 — larghezza nodo 2','mm'),('a','a — braccio del carico','mm'),('e','e — eccentricità da HEd','mm'),('a_p',"a′ = a + e",'mm'),('d','d = hc − d′','mm'),('z','z = 0,8 d','mm'),('a4','a4 = 2(d − z)','mm'),('tan_theta','tanθ = z / a′','-'),('theta','θ adottato','°')]),
                ('Forze e nodi',[('Fc4','Fc4 — corrente compresso','kN'),('Ft','Ft — tirante','kN'),('Fc','Fc — puntone','kN'),('sigma_rd2','σRd,max nodo 2 = k1 ν′ fcd','MPa'),('a3','a3 — faccia puntone nodo 2','mm'),('FEd','FEd = √(VEd² + HEd²)','kN'),('alpha','α = arctan(HEd/VEd)','°'),('a1','a1 = lc cosα','mm'),('beta','β','°'),('a2','a2','mm'),('a_star','a* = a2 sin(θ + β)','mm'),('sigma_rd1','σRd,max nodo 1 = k2 ν′ fcd','MPa')]),
                ('Armature',[('As','As — tirante fornito','mm²'),('As_req','As,req = Ft / fyd','mm²'),('V1',"V′Ed — traliccio 1",'kN'),('V2',"V″Ed — traliccio 2",'kN'),('Fwd','Fwd — forza nelle staffe','kN'),('Asw_min','Asw,min (EC2 J.3)','mm²'),('Asw_req','Asw,req','mm²'),('Asw','Asw — staffe fornite','mm²')]),
                ('Calcestruzzo e puntone',[('VRdc','VRd,c — NTC [4.1.23]','kN'),('sigma_cp','σcp','MPa'),('VRd_max','VRd,max = 0,5 b d ν fcd','kN')])]
        for gi,(title,rows) in enumerate(groups):
            f=ttk.Labelframe(grid,text=title,padding=10); f.grid(row=gi//2,column=gi%2,sticky='nsew',padx=(0 if gi%2==0 else 5,5 if gi%2==0 else 0),pady=5)
            for i,(k,l,u) in enumerate(rows):
                ttk.Label(f,text=l).grid(row=i,column=0,sticky='w',pady=1); v=ttk.Label(f,text='-',width=12,anchor='e'); v.grid(row=i,column=1,sticky='e',padx=(12,6)); ttk.Label(f,text=u).grid(row=i,column=2,sticky='w'); self.labels[k]=v
        self.results_canvas=canv
    def values(self):
        out={}
        for k,v in self.vars.items(): out[k]=v.get() if k in COMBO else parse(v.get())
        return out
    def _set_inputs(self,data):
        self._loading=True
        try:
            for k,v in data.items():
                if k not in self.vars:continue
                if k in COMBO:self.vars[k].set(v)
                elif k in INTERI and isinstance(v,(int,float)):self.vars[k].set(format(v,'g'))
                else:self.vars[k].set(str(v).replace('.',','))
        finally:self._loading=False
    def load_defaults(self):
        self._set_inputs(DEFAULT_INPUTS); self.recalc()
    def _update_states(self):
        forma=self.vars['forma'].get()
        self.entries['hb'].configure(state='disabled' if forma=='Rettangolare' else 'normal')
        self.entries['L1'].configure(state='normal' if forma=='Con smusso' else 'disabled')
    def _edited(self,*args):
        if self._loading: return
        if self._pending: self.after_cancel(self._pending)
        self.status.set('Aggiornamento in corso…')
        self._pending=self.after(300,lambda:self.recalc(False))
    def recalc(self,show_errors=True):
        if self._pending: self.after_cancel(self._pending)
        self._pending=None
        self._update_states()
        try:
            self.res=calculate(self.values())
        except (ValueError,InputError,OverflowError,ZeroDivisionError) as ex:
            self.res=None
            for label in self.labels.values(): label.configure(text='—')
            for labels,bar,esito in self.rows:
                for l in labels: l.configure(text='—')
                bar.delete('all'); esito.configure(text='')
            self.outcome.configure(text='Dati incompleti o non validi',foreground=NO); self.governa.configure(text=''); self.notes.configure(text='')
            self.elev.delete('all'); self.sec.delete('all')
            self.status.set('Dati da correggere: '+str(ex))
            if show_errors: messagebox.showerror('Errore nei dati',str(ex),parent=self)
            return
        r=self.res
        for k,l in self.labels.items(): l.configure(text=fmt(r.get(k),5 if k=='sigma_cp' else 3))
        for labels,bar,esito in self.rows[len(r['verifiche']):]:
            for l in labels: l.configure(text='')
            bar.delete('all'); esito.configure(text='')
        for (labels,bar,esito),t in zip(self.rows,r['verifiche']):
            dec=0 if t['unita']=='mm²' else 2
            if t['key']=='gerarchia': dec=3
            for l,val in zip(labels,[t['label'],fmt(t['domanda'],dec),fmt(t['capacita'],dec),t['unita'],fmt(100*t['eta'],1)+' %']): l.configure(text=val)
            bar.delete('all'); bw=int(bar.cget('width')); col=OK if t['ok'] else NO
            bar.create_rectangle(0,0,max(1,min(1,t['eta'])*bw),20,fill=col,outline='')
            esito.configure(text='OK' if t['ok'] else 'NON OK',foreground=col)
        ok=r['ok']
        self.outcome.configure(text='VERIFICA SODDISFATTA' if ok else 'VERIFICA NON SODDISFATTA',foreground=OK if ok else NO)
        self.governa.configure(text='Sfruttamento massimo '+fmt(100*r['eta_max'],1)+' % — '+r['governa'])
        self.notes.configure(text='\n'.join('• '+a for a in r['avvisi']))
        self.status.set('Calcolo aggiornato'); self.draw()
    def draw(self):
        if not self.res: return
        draw_elevation(self.elev,self.res['inp'],self.res)
        draw_section(self.sec,self.res['inp'],self.res)
    def report(self):
        self.recalc()
        if not self.res:return
        path=filedialog.asksaveasfilename(parent=self,defaultextension='.docx',initialfile='Relazione mensola tozza.docx',filetypes=[('Relazione Word','*.docx')])
        if path:
            try:
                from relazione import export_report
                export_report(path,self.res)
                messagebox.showinfo('Relazione','Relazione Word creata.',parent=self)
            except OSError as exc:messagebox.showerror('Relazione',str(exc),parent=self)
    def save(self):
        p=filedialog.asksaveasfilename(parent=self,defaultextension=ESTENSIONE,filetypes=[('Dati mensola tozza','*'+ESTENSIONE)])
        if p:
            try:
                with open(p,'w',encoding='utf-8') as f: json.dump({'programma':'VerificaMensoleTozze','schema':1,'input':{k:v.get() for k,v in self.vars.items()}},f,ensure_ascii=False,indent=2)
                self.status.set('Dati salvati: '+os.path.basename(p))
            except OSError as exc:messagebox.showerror('Salva dati',str(exc),parent=self)
    def open(self):
        path=filedialog.askopenfilename(parent=self,filetypes=[('Dati mensola tozza','*'+ESTENSIONE),('Tutti i file','*.*')])
        if not path:return
        try:
            with open(path,encoding='utf-8') as f:d=json.load(f)
            data=d.get('input')
            if not isinstance(data,dict):raise InputError('File non riconosciuto: manca la sezione dei dati')
            for k in COMBO:
                if k in data and data[k] not in COMBO[k]:raise InputError(f'Valore non ammesso per {k}: {data[k]}')
            self._set_inputs({**DEFAULT_INPUTS,**data})
        except (OSError,ValueError,InputError) as ex:messagebox.showerror('Apri dati',str(ex),parent=self);return
        self.recalc(False)

if __name__=='__main__' and '--verify-standard' in sys.argv:
    from verifica_standard import check
    check(sys.argv[sys.argv.index('--verify-standard')+1])
    sys.exit(0)
if __name__=='__main__':
    if '--self-test' in sys.argv:
        from verifica_programma import run
        output=run()
        Path=__import__('pathlib').Path
        Path(sys.argv[sys.argv.index('--self-test')+1]).write_text(json.dumps(output,ensure_ascii=False,indent=2),encoding='utf-8')
        sys.exit(0)
    enable_dpi(); app=MensoleApp()
    if '--smoke-test' in sys.argv:
        app.update(); assert app.res is not None
        app.after(500,app.destroy)
    app.mainloop()
