from standard_comune import FixedInputPane,standardizza
# -*- coding: utf-8 -*-
import json, math, os, sys, tkinter as tk
from tkinter import ttk, messagebox, filedialog
from schemi import draw_plan, draw_section
from pannello_esito import barre_esito, riga
from calc_engine_interfaccia import calculate, DEFAULT_SURFACE, DEFAULT_BEAM, InputError, SURFACES

BG='#f4f6f9'; HEADER='#10233a'; ACCENT='#1a4d7a'; OK='#0a7a2a'; NO='#b30000'; STEEL='#c0392b'
AUTORE='Ing. Febbo Marco'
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
        ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID('Marco.VerificaInterfacceCA.5')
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

class CheckWindow(tk.Toplevel):
    def __init__(self, master, mode):
        super().__init__(master); self.mode=mode; self.vars={}; self.entries={}; self.scale=1.; self.res=None; self._pending=None; self._loading=True
        title='Superficie con spinotti' if mode=='surface' else 'Trave con staffe a passo'
        self.title(title); self.geometry('1440x880'); self.minsize(1040,680); self.configure(bg=BG)
        self.protocol('WM_DELETE_WINDOW', self.withdraw)
        self._images={}
        self._build_menu()
        self._build(title); self.load_defaults()
        from adattamento_monitor import MonitorAdapter
        self.monitor_adapter=MonitorAdapter(self)
        standardizza(self)
    def _build_menu(self):
        menubar=tk.Menu(self)
        mf=tk.Menu(menubar,tearoff=0); mf.add_command(label='Apri dati...',command=self.open); mf.add_command(label='Salva dati...',command=self.save); mf.add_command(label='Relazione Word...',command=self.report);mf.add_separator(); mf.add_command(label='Chiudi',command=self.withdraw); menubar.add_cascade(label='File',menu=mf)
        mc=tk.Menu(menubar,tearoff=0); mc.add_command(label='Calcola',command=self.recalc); menubar.add_cascade(label='Calcolo',menu=mc)
        mh=tk.Menu(menubar,tearoff=0); mh.add_command(label='Informazioni',command=lambda:messagebox.showinfo('Informazioni','Verifica interfacce in c.a.\n\n'+AUTORE,parent=self)); menubar.add_cascade(label='?',menu=mh)
        self.configure(menu=menubar)
    def _build(self,title):
        head=tk.Frame(self,bg=HEADER,padx=12,pady=4); head.pack(fill='x')
        add_logo(self,head)
        tk.Label(head,text='Verifica interfaccia c.a. gettato in tempi successivi',bg=HEADER,fg='white',font=('Segoe UI Semibold',12)).pack(side='left')
        tk.Label(head,text='   |   '+title+'   |   '+AUTORE,bg=HEADER,fg='#c8d8ea',font=('Segoe UI',10,'italic')).pack(side='left')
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
            if widget is self.input_canvas:
                self.input_canvas.yview_scroll(-int(event.delta/120),'units');return 'break'
            widget=getattr(widget,'master',None)
    def _entry(self,p,row,key,label,unit,kind='entry'):
        ttk.Label(p,text=label).grid(row=row,column=0,sticky='w',padx=(3,4),pady=2)
        if kind=='combo':
            v=tk.StringVar(); w=ttk.Combobox(p,textvariable=v,values=list(SURFACES),state='readonly',width=1)
        else:
            v=tk.StringVar(); w=tk.Entry(p,textvariable=v,width=1,justify='left',font=('Segoe UI',10),relief='flat',bd=0,highlightthickness=1,highlightbackground='#a6a6a6',highlightcolor=ACCENT,selectbackground='#c8def4',selectforeground='#10233a')
        p.columnconfigure(1,minsize=115);w.grid(row=row,column=1,sticky='ew',pady=2); ttk.Label(p,text=unit,width=7).grid(row=row,column=2,sticky='w',padx=(6,0)); self.vars[key]=v;self.entries[key]=w; v.trace_add('write',self._edited)
    def _section(self,p,row,text): ttk.Label(p,text=text,foreground=ACCENT,font=('Segoe UI',10,'bold')).grid(row=row,column=0,columnspan=3,sticky='w',pady=(10,4))
    def _inputs(self,p):
        r=0; self._section(p,r,'AZIONI E GEOMETRIA'); r+=1
        for x in [('v_direct','vEdi,diretto — tensione assegnata','MPa'),('VEd','VEd — taglio di progetto','kN')]: self._entry(p,r,*x); r+=1
        if self.mode=='surface':
            for x in [('a','a — lato 1 superficie','mm'),('b','b — lato 2 superficie','mm')]: self._entry(p,r,*x); r+=1
        else:
            for x in [('beta','β — quota di taglio trasferita','-'),('bi','bi — larghezza efficace','mm'),('h','h — altezza di calcolo per d','mm'),('c_eff','c_eff — copriferro netto per d','mm'),('z','z — braccio sez. composta (0 = 0,9d)','mm'),('s','s — passo staffe','mm')]: self._entry(p,r,*x); r+=1
        self._entry(p,r,'sigma_n','σn — tensione normale (+ compr.)','MPa'); r+=1
        self._section(p,r,'MATERIALI'); r+=1
        for x in [('fck','fck — resistenza cls','MPa'),('ktc','ktc — carichi di lunga durata (5.3)','-'),('gamma_c','γc','-'),('fyk','fyk — resistenza acciaio','MPa'),('gamma_s','γs','-')]: self._entry(p,r,*x); r+=1
        self._section(p,r,'PARAMETRI INTERFACCIA'); r+=1
        self._entry(p,r,'surface','Classe superficie','-',kind='combo'); r+=1
        self._entry(p,r,'k_denti','Ai,denti/Ai — solo superficie dentata','-'); r+=1
        self._section(p,r,'ARMATURA DI CONNESSIONE'); r+=1
        lab='ϕ spinotti attraversanti' if self.mode=='surface' else 'ϕ staffe attraversanti'
        nlab='n spinotti efficaci' if self.mode=='surface' else 'n bracci di staffa efficaci'
        for x in [('phi',lab,'mm'),('n',nlab,'-'),('alpha','α — angolo rispetto interfaccia','°')]: self._entry(p,r,*x); r+=1
        if self.mode=='surface':
            self.entries['n'].configure(state='readonly')
            for data in [('nx','nx — colonne lungo x (lato a)','-'),('ny','ny — righe lungo y (lato b)','-'),('sx','sx — distanza spinotti in x','mm'),('sy','sy — distanza spinotti in y','mm')]:
                self._entry(p,r,*data);r+=1
        p.columnconfigure(0,weight=1)
    def _results_tab(self):
        tab=ttk.Frame(self.nb,padding=10); self.nb.add(tab,text='Risultati')
        self.labels={}; box=ttk.Labelframe(tab,text='Verifica UNI EN 1992-1-1:2024 §8.2.6',padding=10); box.pack(fill='x')
        self.esito=barre_esito(tab,'Sfruttamento — UNI EN 1992-1-1:2024 §8.2.6',before=box)  # barre in cima alla scheda Risultati
        rows=[('Ai','Ai — superficie interfaccia','mm²'),('Asi','Asi — armatura efficace','mm²'),('rho','ρi — rapporto armatura','-'),('tau_E','τEdi — tensione di progetto','MPa'),('cohesion','Contributo coesivo','MPa'),('friction','Contributo attrito','MPa'),('steel','Contributo armatura','MPa'),('tau_R','τRdi — resistenza di progetto','MPa'),('tau_max','τRdi,max — limite superiore','MPa'),('VR','VRdi — taglio resistente','kN'),('index','Indice τEdi/τRdi','-'),('Asi_req','Asi,req — armatura richiesta','mm²')]+([('n_req','n,req — spinotti minimi con ϕ assegnato','-')] if self.mode=='surface' else [('s_max','smax — passo massimo con n e ϕ assegnati','mm')])+[('fcd','fcd = ηcc·ktc·fck/γC','MPa')]
        for i,(k,l,u) in enumerate(rows):
            ttk.Label(box,text=l).grid(row=i,column=0,sticky='w',pady=2); v=ttk.Label(box,text='-',width=18,anchor='e'); v.grid(row=i,column=1,sticky='e',padx=(20,8)); ttk.Label(box,text=u).grid(row=i,column=2,sticky='w'); self.labels[k]=v
        self.outcome=ttk.Label(tab,text='-',font=('Segoe UI',13,'bold')); self.outcome.pack(anchor='w',pady=(14,3))
        self.upper=ttk.Label(tab,text='-',font=('Segoe UI',11,'bold')); self.upper.pack(anchor='w')
        self.avvisi=ttk.Label(tab,text='',foreground=NO,wraplength=760,justify='left'); self.avvisi.pack(anchor='w',pady=(8,0))
        # i limiti non implementati sono dichiarati nella relazione Word (richiesta di togliere le note dall'interfaccia)
    def _geometry_tab(self):
        tab=ttk.Frame(self.nb,padding=10); self.nb.add(tab,text='Geometria e armature')
        wrap=ttk.Frame(tab); wrap.pack(fill='both',expand=True); wrap.columnconfigure((0,1),weight=1); wrap.rowconfigure(0,weight=1)
        b1=ttk.Labelframe(wrap,text='Pianta',padding=8); b2=ttk.Labelframe(wrap,text='Sezione',padding=8); b1.grid(row=0,column=0,sticky='nsew',padx=(0,5)); b2.grid(row=0,column=1,sticky='nsew',padx=(5,0))
        self.plan=tk.Canvas(b1,bg='white',highlightthickness=1,highlightbackground='#c7ccd4'); self.sec=tk.Canvas(b2,bg='white',highlightthickness=1,highlightbackground='#c7ccd4'); self.plan.pack(fill='both',expand=True); self.sec.pack(fill='both',expand=True)
        self.plan.bind('<Configure>',lambda e:self.draw()); self.sec.bind('<Configure>',lambda e:self.draw())
    def values(self):
        out={}
        for k,v in self.vars.items(): out[k]=v.get() if k=='surface' else parse(v.get())
        if self.mode=='surface':out['n']=out['nx']*out['ny']
        return out
    def load_defaults(self):
        d=DEFAULT_SURFACE if self.mode=='surface' else DEFAULT_BEAM
        for k,v in d.items(): self.vars[k].set(str(v).replace('.',',') if k!='surface' else v)
        self._loading=False; self.recalc()
    def _edited(self,*args):
        if self._loading: return
        if self._pending: self.after_cancel(self._pending)
        self.status.set('Aggiornamento in corso…')
        self._pending=self.after(300,lambda:self.recalc(False))
    def recalc(self,show_errors=True):
        if self._pending:
            self.after_cancel(self._pending)
        self._pending=None
        try:
            values=self.values()
            if not all(math.isfinite(v) for k,v in values.items() if k!='surface'): raise InputError('Inserire valori numerici finiti')
            self.res=calculate(values,self.mode)
            if self.mode=='surface':
                self._loading=True;self.vars['n'].set(format(values['n'],'.10g'));self._loading=False
            self._draw_values=values.copy()
        except (ValueError,InputError,OverflowError,ZeroDivisionError) as ex:
            self.res=None
            for label in self.labels.values(): label.configure(text='—')
            self.outcome.configure(text='Dati incompleti o non validi',foreground=NO); self.upper.configure(text='')
            self.esito.svuota('Dati incompleti o non validi')
            self.plan.delete('all'); self.sec.delete('all')
            self.status.set('Dati da correggere: '+str(ex))
            if show_errors: messagebox.showerror('Errore nei dati',str(ex),parent=self)
            return
        for k,l in self.labels.items(): l.configure(text=fmt(self.res.get(k),5 if k=='rho' else (0 if k=='n_req' else 3)))
        ok=self.res['ok']; self.outcome.configure(text='VERIFICA SODDISFATTA' if ok else 'VERIFICA NON SODDISFATTA',foreground=OK if ok else NO)
        up=self.res['upper_ok']; self.upper.configure(text='LIMITE SUPERIORE SODDISFATTO' if up else 'LIMITE SUPERIORE NON SODDISFATTO',foreground=OK if up else NO)
        self.avvisi.configure(text='\n'.join('Avviso: '+a for a in self.res['avvisi']))
        r=self.res
        self.esito.mostra([riga('Resistenza τRdi (8.76)',r['tau_E'],r['tau_R'],'MPa',dec=3),
                           riga('Limite τRdi,max (8.76)',r['tau_E'],r['tau_max'],'MPa',dec=3)],ok=r['ok'] and r['upper_ok'])
        self.status.set('Calcolo aggiornato'+(' — '+'; '.join(self.res['avvisi']) if self.res['avvisi'] else '')); self.draw()
    def draw(self):
        if not self.res: return
        vals=self._draw_values
        draw_plan(self.plan,vals,self.mode)
        draw_section(self.sec,vals,self.mode,self.res)
    def report(self):
        self.recalc()
        if not self.res:return
        path=filedialog.asksaveasfilename(parent=self,defaultextension='.docx',initialfile='Relazione interfaccia cls.docx',filetypes=[('Relazione Word','*.docx')])
        if path:
            try:
                from relazione_interfaccia import export_report
                export_report(path,self.values(),self.mode,self.res)
                messagebox.showinfo('Relazione','Relazione Word creata.',parent=self)
            except OSError as exc:messagebox.showerror('Relazione',str(exc),parent=self)
    def save(self):
        p=filedialog.asksaveasfilename(parent=self,defaultextension='.vica',filetypes=[('Dati verifica interfaccia','*.vica')]);
        if p:
            with open(p,'w',encoding='utf-8') as f: json.dump({'mode':self.mode,'input':{k:v.get() for k,v in self.vars.items()}},f,ensure_ascii=False,indent=2)
    def open(self):
        path=filedialog.askopenfilename(parent=self,filetypes=[('Dati verifica interfaccia','*.vica'),('Tutti i file','*.*')])
        if not path:return
        try:
            with open(path,encoding='utf-8') as f:d=json.load(f)
            if d.get('mode',self.mode)!=self.mode:raise InputError('Aprire il progetto nella tipologia di verifica corrispondente')
            data=d.get('input',{})
            defaults=DEFAULT_SURFACE if self.mode=='surface' else DEFAULT_BEAM
            if 'ktc' not in data and 'alpha_cc' in data:data['ktc']=data['alpha_cc']  # progetti precedenti: αcc diventa ktc
            data={**defaults,**data}
            if self.mode=='surface' and 'nx' not in d.get('input',{}):
                n=parse(data['n'])
                if not n.is_integer() or n<1:raise InputError('Il numero di spinotti precedente non è intero')
                nx=2 if int(n)%2==0 else 1;ny=int(n)//nx
                data.update(nx=nx,ny=ny,sx=parse(data['a'])/(nx+1),sy=parse(data['b'])/(ny+1))
            self._loading=True
            for k,v in data.items():
                if k in self.vars:self.vars[k].set(str(v).replace('.',',') if k!='surface' else v)
        except (OSError,ValueError,InputError) as ex:messagebox.showerror('Apri dati',str(ex),parent=self)
        finally:self._loading=False
        self.recalc(False)

class Launcher(tk.Tk):
    def __init__(self):
        super().__init__(); self.title('Verifica interfacce in c.a.'); self.geometry('900x440'); self.minsize(800,390); self.configure(bg=BG)
        self.tk.call('tk','scaling',self.winfo_fpixels('1i')/72)
        self.option_add('*Font',('Segoe UI',10))
        style=ttk.Style(self); style.theme_use('clam'); style.configure('.',font=('Segoe UI',10),background=BG); style.configure('TFrame',background=BG); style.configure('TLabel',background=BG)
        menubar=tk.Menu(self); mf=tk.Menu(menubar,tearoff=0); mf.add_command(label='Esci',command=self.destroy); menubar.add_cascade(label='File',menu=mf); mc=tk.Menu(menubar,tearoff=0); mc.add_command(label='Superficie con spinotti',command=lambda:self.open_mode('surface')); mc.add_command(label='Trave con staffe a passo',command=lambda:self.open_mode('beam')); menubar.add_cascade(label='Calcolo',menu=mc); mh=tk.Menu(menubar,tearoff=0); mh.add_command(label='Informazioni',command=lambda:messagebox.showinfo('Informazioni','Verifica delle interfacce in c.a.\n\n'+AUTORE,parent=self)); menubar.add_cascade(label='?',menu=mh); self.configure(menu=menubar)
        head=tk.Frame(self,bg=HEADER,padx=18,pady=8); head.pack(fill='x'); add_logo(self,head); tk.Label(head,text='Verifica delle interfacce in calcestruzzo armato',bg=HEADER,fg='white',font=('Segoe UI Semibold',15)).pack(anchor='w'); tk.Label(head,text='UNI EN 1992-1-1:2024 §8.2.6   |   '+AUTORE,bg=HEADER,fg='#c8d8ea',font=('Segoe UI',10,'italic')).pack(anchor='w',pady=(4,0))
        ttk.Label(self,text='Seleziona la tipologia di verifica',foreground=ACCENT,font=('Segoe UI',12,'bold')).pack(pady=(28,18))
        cards=ttk.Frame(self); cards.pack(fill='both',expand=True,padx=35,pady=(0,30)); cards.columnconfigure((0,1),weight=1)
        self.windows={}
        self._card(cards,0,'Superficie con spinotti','Area di ripresa con spinotti distribuiti','surface')
        self._card(cards,1,'Trave con staffe a passo','Interfaccia longitudinale con staffe a passo','beam')
        from adattamento_monitor import MonitorAdapter
        self.monitor_adapter=MonitorAdapter(self)
        standardizza(self)
    def _card(self,p,col,title,sub,mode):
        f=ttk.Frame(p,padding=18,relief='solid',borderwidth=1); f.grid(row=0,column=col,sticky='nsew',padx=8); ttk.Label(f,text=title,justify='center',font=('Segoe UI',12,'bold')).pack(pady=(8,6)); ttk.Label(f,text=sub,justify='center').pack(pady=(0,16)); ttk.Button(f,text='Avvia la verifica',command=lambda:self.open_mode(mode)).pack(ipadx=18,ipady=7)
    def open_mode(self,mode):
        if mode not in self.windows or not self.windows[mode].winfo_exists(): self.windows[mode]=CheckWindow(self,mode)
        else: self.windows[mode].deiconify(); self.windows[mode].lift()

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
    enable_dpi(); app=Launcher()
    if '--smoke-test' in sys.argv:
        app.open_mode('surface'); app.open_mode('beam'); app.update()
        assert all(w.res is not None for w in app.windows.values())
        app.after(500,app.destroy)
    app.mainloop()
