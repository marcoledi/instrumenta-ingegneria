"""Interfaccia desktop autonoma, libreria standard Python."""
from standard_comune import FixedInputPane,standardizza
import sys,json,csv,ctypes
from pathlib import Path
import tkinter as tk
from tkinter import ttk,font as tf,filedialog,messagebox
from calc_engine import *
BLUE='#1a4d7a';BG='#f4f6f9';HEADER='#10233a'
def high_dpi():
    if sys.platform=='win32':
        try:ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID('Marco.AzioneTemperatura.1');ctypes.windll.user32.SetProcessDpiAwarenessContext(ctypes.c_void_p(-4))
        except Exception:pass
class App:
    def __init__(self,root):
        self.root=root;self.pending=None;self.loading=True;self.result=None;self.signature=None;self.scale=1
        root.title('Azione della temperatura — v1.2');root.geometry('1440x900');root.minsize(780,520);root.configure(bg=BG)
        try:root.iconbitmap(str(BASE/'assets/icona.ico'))
        except tk.TclError:pass
        self.fonts={n:tf.Font(family='Segoe UI Semibold' if n=='title' else 'Segoe UI',size=-s,weight=w) for n,s,w in [('body',13,'normal'),('bold',13,'bold'),('title',16,'normal'),('small',12,'normal'),('big',16,'bold')]}
        root.option_add('*Font',self.fonts['body']);self.style=ttk.Style();self.style.theme_use('clam')
        self.style.configure('.',background=BG,font=self.fonts['body']);self.style.configure('TFrame',background=BG);self.style.configure('TLabel',background=BG);self.style.configure('TLabelframe',background=BG,bordercolor='#a9b0b9');self.style.configure('TLabelframe.Label',background=BG,foreground=BLUE,font=self.fonts['bold']);self.style.configure('Section.TLabel',foreground=BLUE,font=self.fonts['bold'])
        self.style.configure('Treeview',font=self.fonts['body'],rowheight=26,background='white',fieldbackground='white',bordercolor='#c7ccd4');self.style.configure('Treeview.Heading',font=self.fonts['bold']);self.style.map('Treeview',background=[('selected','#d4e6f7')],foreground=[('selected','#10233a')])
        self.style.configure('TCombobox',padding=(8,3));self.style.configure('TButton',padding=(10,5));self.style.configure('TNotebook.Tab',padding=(14,7),font=self.fonts['body'])
        bar=tk.Frame(root,bg=HEADER);bar.pack(fill='x');self.logolabel=tk.Label(bar,bg=HEADER);self.logolabel.pack(side='left',padx=(12,10),pady=4)
        tk.Label(bar,text='Azione della temperatura',font=self.fonts['title'],fg='white',bg=HEADER).pack(side='left')
        tk.Label(bar,text='   |   Ing. Marco Febbo',font=self.fonts['body'],fg='#c8d8ea',bg=HEADER).pack(side='left')
        tools=ttk.Frame(root);tools.pack(fill='x',padx=10,pady=8)
        for title,cmd in [('Calcola',self.recalc),('Apri dati…',self.load),('Salva dati',self.save),('Esporta CSV',self.export),('Relazione Word',self.report)]:ttk.Button(tools,text=title,command=cmd).pack(side='left',padx=(0,8))
        menu=tk.Menu(root);fm=tk.Menu(menu,tearoff=False);fm.add_command(label='Apri dati',command=self.load);fm.add_command(label='Salva dati',command=self.save);fm.add_command(label='Esporta CSV',command=self.export);fm.add_command(label='Relazione di calcolo',command=self.report);fm.add_separator();fm.add_command(label='Esci',command=root.destroy);menu.add_cascade(label='File',menu=fm)
        cm=tk.Menu(menu,tearoff=False);cm.add_command(label='Aggiorna  F5',command=self.recalc);menu.add_cascade(label='Calcolo',menu=cm);hm=tk.Menu(menu,tearoff=False);hm.add_command(label='Informazioni',command=lambda:messagebox.showinfo('Informazioni','Azione della temperatura v1.2\nNTC 2018 §3.5 — EN 1991-1-5:2003\nLe azioni calcolate non costituiscono una verifica di resistenza.'));menu.add_cascade(label='?',menu=hm);root.config(menu=menu)
        root.bind('<F5>',lambda e:self.recalc());root.bind('<Control-s>',lambda e:self.save());root.bind('<Control-o>',lambda e:self.load())
        self.status=ttk.Label(root,text='',relief='sunken',anchor='w',padding=(8,4));self.status.pack(side='bottom',fill='x')
        self.pane=FixedInputPane(root);self.pane.pack(fill='both',expand=True,padx=10,pady=(0,6))
        left=ttk.Frame(self.pane);right=ttk.Frame(self.pane);self.pane.add(left,weight=0);self.pane.add(right,weight=1)
        ttk.Label(left,text='DATI DI INPUT',foreground=BLUE,font=self.fonts['bold']).pack(anchor='w',pady=6)
        self.vars={k:tk.StringVar(value=str(v)) for k,v in DEFAULT.items()};self.widgets={};self.holders={};self.labels=[]
        modebox=ttk.LabelFrame(left,text='OPERA',padding=(4,7));modebox.pack(fill='x',pady=8,padx=2)
        self.field(modebox,'mode','Tipo di opera',['Ponti','Edifici','Industriale'])
        self.sc=tk.Canvas(left,bg=BG,highlightthickness=0);sb=ttk.Scrollbar(left,orient='vertical',command=self.sc.yview);sb.pack(side='right',fill='y');self.sc.pack(fill='both',expand=True);self.sc.configure(yscrollcommand=sb.set)
        self.inner=ttk.Frame(self.sc);self.window=self.sc.create_window(0,0,window=self.inner,anchor='nw');self.inner.bind('<Configure>',lambda e:self.sc.configure(scrollregion=self.sc.bbox('all')));self.sc.bind('<Configure>',lambda e:self.sc.itemconfigure(self.window,width=e.width))
        self.bridgebox=ttk.Frame(self.inner);self.otherbox=ttk.Frame(self.inner)
        self.group(self.bridgebox,'SITO E TEMPERATURA INIZIALE',[('bridge_province','Prov — Provincia',sorted(PROVINCE)),('bridge_altitude','as — Quota del sito [m]',None),('bridge_t0','T0 — Temperatura iniziale [°C]',None)])
        self.group(self.bridgebox,'IMPALCATO E PAVIMENTAZIONE',[('deck','Tipo di impalcato',DECKS),('surface','Rivestimento superiore',SURFACES),('member','Elementi o cavi',['Elementi principali','Cavi chiari','Cavi scuri','Non applicabile']),('steel_minus3','Te,max − 3 °C (acciaio, fig. 6.1 nota 2)',['No','Sì'])])
        self.group(self.bridgebox,'APPOGGI E GIUNTI',[('bearing_increment','Maggiorazione ΔTN appoggi/giunti [°C]',None)])
        self.group(self.otherbox,'SITO E SUPERFICI',[('province','Prov — Provincia',sorted(PROVINCE)),('altitude','as — Quota del sito [m]',None),('t0','T0 — Temperatura iniziale [°C]',None),('orientation','Orientamento superficie',['Nord-Est','Sud-Ovest / orizzontale']),('colour','Colore della superficie',['Riflettente','Chiara','Scura']),('material','Materiale',list(ALPHA)),('tint','Tint — Aria interna informativa [°C]',None)])
        self.buildbox=ttk.Frame(self.otherbox);self.group(self.buildbox,'EDIFICI',[('protected','Struttura protetta',['Sì','No'])])
        self.indbox=ttk.Frame(self.otherbox);self.group(self.indbox,'PROCESSO INDUSTRIALE',[('industrial_type','Tipologia industriale',['Generico','Condotta in calcestruzzo']),('process_max','Top,max — Massimo processo [°C]',None),('process_min','Top,min — Minimo processo [°C]',None)])
        self.tabs=ttk.Notebook(right);self.tabs.pack(fill='both',expand=True);self.trees={}
        self.canvas=None;self.summaries={}  # grafico della scheda Clima e parametri rimosso su richiesta (dicembre 2026)
        self.climate_frame=None
        for name in ['Clima e parametri','Componenti','Combinazioni ponti']:
            fr=ttk.Frame(self.tabs,padding=(8,6));self.tabs.add(fr,text=name.upper());ttk.Label(fr,text=name,style='Section.TLabel').pack(anchor='w',pady=(2,6));summary=ttk.Label(fr,text='',font=self.fonts['big'],foreground=BLUE,wraplength=700);summary.pack(side='bottom',anchor='w',pady=(8,4));self.summaries[name]=summary;box=ttk.LabelFrame(fr,text='Valori calcolati' if name!='Combinazioni ponti' else 'Casi di carico',padding=5);box.pack(fill='both',expand=True);tree=ttk.Treeview(box,columns=('val','unit','status'),show='tree headings');tree.heading('#0',text='Grandezza' if name!='Combinazioni ponti' else 'Caso di carico');tree.heading('val',text='Valore' if name!='Combinazioni ponti' else 'Uniforme [°C]');tree.heading('unit',text='Unità' if name!='Combinazioni ponti' else 'Differenziale [°C]');tree.heading('status',text='Tipo di risultato');tree.column('#0',width=400,minwidth=200);tree.column('val',width=100,minwidth=85,stretch=False,anchor='e');tree.column('unit',width=75,minwidth=65,stretch=False,anchor='center');tree.column('status',width=145,minwidth=135,stretch=False)
            vs=ttk.Scrollbar(box,orient='vertical',command=tree.yview);hs=ttk.Scrollbar(box,orient='horizontal',command=tree.xview);tree.configure(yscrollcommand=vs.set,xscrollcommand=hs.set);vs.pack(side='right',fill='y');hs.pack(side='bottom',fill='x');tree.pack(fill='both',expand=True);tree.tag_configure('odd',background='#e7eef5');tree.tag_configure('even',background='#f3f6fa');tree.bind('<<TreeviewSelect>>',self.help_row);self.trees[name]=tree
            if name=='Clima e parametri':self.climate_frame=fr
            if name=='Componenti':
                # TEM-03: note e limiti d'uso visibili anche nell'interfaccia (la scheda Note è rimossa dallo standard).
                self.notes_label=ttk.Label(fr,text='',wraplength=700,justify='left',foreground='#47596b');self.notes_label.pack(side='bottom',anchor='w',fill='x',pady=(8,2),before=box)
            if name=='Combinazioni ponti':self.tabs.forget(fr)
            summary.pack_forget()
        notesframe=ttk.Frame(self.tabs);self.tabs.add(notesframe,text='Note e riferimenti');self.notes=tk.Text(notesframe,wrap='word',bg='white',relief='flat',padx=18,pady=18,font=self.fonts['body']);self.notes.pack(fill='both',expand=True)
        self.help=ttk.Label(right,text='',foreground=BLUE,wraplength=750);self.help.pack(side='bottom',before=self.tabs,fill='x',pady=(6,4))
        right.bind('<Configure>',lambda e:self.wrap_right(e.width))
        for var in self.vars.values():var.trace_add('write',self.changed)
        root.bind_all('<MouseWheel>',self.wheel,add='+');self.loading=False;root.after(80,self.initial)
        from geografia_ui import installa_temperatura
        installa_temperatura(self,BASE)
        standardizza(self)
    def field(self,parent,key,label,options=None):
        fr=ttk.Frame(parent);fr.pack(fill='x',padx=6,pady=3);lab=ttk.Label(fr,text=label);lab.pack(side='left');self.labels.append(label)
        holder=ttk.Frame(fr,width=250,height=30);holder.pack(side='right',padx=(12,0));holder.pack_propagate(False);self.holders[key]=holder
        if options:w=ttk.Combobox(holder,textvariable=self.vars[key],values=options,state='readonly',width=23)
        else:w=tk.Entry(holder,textvariable=self.vars[key],width=23,relief='flat',bd=0,highlightthickness=1,highlightbackground='#a6a6a6',highlightcolor=BLUE,selectbackground='#c7e1fa',selectforeground='black',insertwidth=1)
        w.pack(fill='both',expand=True);self.widgets[key]=w
    def group(self,parent,title,fields):
        fr=ttk.LabelFrame(parent,text=title,padding=(4,7));fr.pack(fill='x',pady=8,padx=2)
        for args in fields:self.field(fr,*args)
    def initial(self):
        self.pane.sashpos(0,600);self.monitor=None
        try:
            from monitor_dpi import MonitorWindows
            self.monitor=MonitorWindows(self.root)
        except Exception:pass
        self.poll();self.recalc()
    def poll(self):
        try:
            state=self.monitor.read() if self.monitor else (0,96,(0,0,self.root.winfo_screenwidth(),self.root.winfo_screenheight()))
            if state and state!=self.signature:
                self.signature=state
                from monitor_dpi import scala_monitor
                self.scale=scala_monitor(state[1],state[2]);s=self.scale
                self.root.tk.call('tk','scaling',s*96/72)
                for key,size in [('body',13),('bold',13),('title',16),('small',12),('big',16)]:self.fonts[key].configure(size=-round(size*s))
                for name in ['TkDefaultFont','TkMenuFont','TkTextFont','TkHeadingFont']:
                    try:tf.nametofont(name).configure(family='Segoe UI',size=-round(13*s))
                    except tk.TclError:pass
                self.style.configure('Treeview',rowheight=round(26*s));self.style.configure('TButton',padding=(round(10*s),round(5*s)));self.style.configure('TNotebook.Tab',padding=(round(14*s),round(7*s)))
                n=min([32,48,64,96,128],key=lambda n:abs(n-32*s));self.logo=tk.PhotoImage(file=str(BASE/f'assets/logo{n}.png'));self.logolabel.configure(image=self.logo)
                width=max(self.fonts['body'].measure(v) for v in ['Sud-Ovest / orizzontale','Calcestruzzo precompresso','Condotta in calcestruzzo'])+round(30*s)
                chars=max(12,round(width/max(1,self.fonts['body'].measure('0'))))
                for w in self.widgets.values():w.configure(width=chars)
                for holder in self.holders.values():holder.configure(width=round(width),height=round(29*s))
                self.root.update_idletasks();left=max(self.fonts['body'].measure(l) for l in self.labels)+width+round(65*s);self.pane.sashpos(0,round(left));self.wrap_right(max(300,self.root.winfo_width()-left-40));self.resize_tables()
                if self.monitor:self.monitor.fit(state[2],s)
                self.draw()
        except tk.TclError:return
        self.root.after(400,self.poll)
    def wheel(self,event):
        w=event.widget
        while w:
            if w==self.inner or w==self.sc:self.sc.yview_scroll(-int(event.delta/120),'units');return 'break'
            w=getattr(w,'master',None)
    def wrap_right(self,width):
        self.help.configure(wraplength=max(200,width-12))
        for summary in self.summaries.values():summary.configure(wraplength=max(200,width-30))
        self.notes_label.configure(wraplength=max(200,width-30))
    def resize_tables(self):
        for name,tree in self.trees.items():
            labels=[tree.item(i,'text') for i in tree.get_children()];tree.column('#0',width=max([round(300*self.scale)]+[self.fonts['body'].measure(t)+round(25*self.scale) for t in labels]));tree.column('val',width=round((120 if name=='Combinazioni ponti' else 100)*self.scale),minwidth=round(85*self.scale));tree.column('unit',width=round((145 if name=='Combinazioni ponti' else 75)*self.scale),minwidth=round(65*self.scale));tree.column('status',width=self.fonts['body'].measure('Caso da applicare')+round(25*self.scale),minwidth=self.fonts['body'].measure('Non applicabile')+round(20*self.scale))
    def changed(self,*args):
        if self.loading:return
        if self.pending:self.root.after_cancel(self.pending)
        self.pending=self.root.after(300,self.recalc)
    def parameters(self):return {k:v.get() for k,v in self.vars.items()}
    def recalc(self):
        if self.pending:self.root.after_cancel(self.pending);self.pending=None
        mode=self.vars['mode'].get();self.bridgebox.pack_forget();self.otherbox.pack_forget();self.buildbox.pack_forget();self.indbox.pack_forget()
        if mode=='Ponti':self.bridgebox.pack(fill='x')
        else:
            self.otherbox.pack(fill='x');(self.buildbox if mode=='Edifici' else self.indbox).pack(fill='x')
        for tree in self.trees.values():tree.delete(*tree.get_children())
        try:
            if mode!='Ponti':number(self.parameters(),'tint')
            self.result=calculate(self.parameters());self.status.configure(text='Stime limite industriali' if mode=='Industriale' else 'Azioni termiche calcolate',foreground=BLUE)
        except ValueError as e:
            self.result=None;self.status.configure(text=str(e),foreground='#b30000');self.set_notes('Correggere i dati di input per aggiornare i risultati.');self.help.configure(text='')
            for summary in self.summaries.values():summary.configure(text='DATI DA CORREGGERE')
            self.draw();return
        self.rowmap={}
        for r in self.result['rows']:
            tree=self.trees[r['group']];i=len(tree.get_children());iid=tree.insert('', 'end',text=f"{r['key']} — {r['name']}",values=('—' if r['value'] is None else fmt(r['value']),r['unit'],r['status']),tags=('odd' if i%2 else 'even',));self.rowmap[(str(tree),iid)]=r
        for name,tree in self.trees.items():
            labels=[tree.item(i,'text') for i in tree.get_children()];tree.column('#0',width=max([round(340*self.scale)]+[self.fonts['body'].measure(t)+round(30*self.scale) for t in labels]));tree.column('status',width=self.fonts['body'].measure('Non applicabile')+round(25*self.scale))
        for i,(name,u,g) in enumerate(self.result['combinations']):
            tree=self.trees['Componenti']
            tree.insert('','end',text=name+' — uniforme',values=(fmt(u),'°C','Caso da applicare'),tags=('odd' if i%2 else 'even',))
            tree.insert('','end',text=name+' — differenziale',values=(fmt(g),'°C','Caso da applicare'),tags=('odd' if i%2 else 'even',))
        self.resize_tables()
        self.summaries['Clima e parametri'].configure(text='PARAMETRI CLIMATICI E TERMICI CALCOLATI')
        self.summaries['Componenti'].configure(text='STIME LIMITE INDUSTRIALI' if mode=='Industriale' else 'COMPONENTI TERMICHE CALCOLATE')
        self.summaries['Combinazioni ponti'].configure(text='8 CASI DI CARICO DA APPLICARE' if mode=='Ponti' else 'NON APPLICABILE AL TIPO DI OPERA')
        self.set_notes('\n\n'.join(self.result['notes'])+'\n\nRiferimenti: NTC 2018 §3.5; EN 1991-1-5:2003 §§5, 6 e 7.\n\nLe temperature vanno applicate al modello strutturale per determinare gli effetti. Il software non esegue verifiche di resistenza.');self.help.configure(text='Selezionare una riga per leggere il significato della grandezza e le note.');self.draw()
    def set_notes(self,text):self.notes_label.configure(text='• '+text.replace('\n\n','\n• '));self.notes.configure(state='normal');self.notes.delete('1.0','end');self.notes.insert('1.0',text);self.notes.configure(state='disabled')
    def help_row(self,event):
        tr=event.widget;sel=tr.selection()
        if sel and (str(tr),sel[0]) in self.rowmap:
            r=self.rowmap[(str(tr),sel[0])];self.help.configure(text=f"{r['key']} — {r['name']}. {r['note']}")
    def draw(self):
        c=self.canvas
        if c is None:return
        c.delete('all');w=c.winfo_width();h=c.winfo_height();s=self.scale
        if w<100 or not self.result:return
        r=self.result;v=r['values'];f=self.fonts['body'];small=self.fonts['small'];title=self.fonts['bold']
        def text(x,y,t,**kw):return c.create_text(x,y,text=t,font=kw.pop('font',f),fill=kw.pop('fill','#183044'),**kw)
        text(25*s,25*s,f"{r['mode']} — {r['province']} — quota {fmt(r['altitude'])} m",anchor='nw',font=title)
        lo=min(v['Tmin'],r['t0'],v.get('Te,min') if v.get('Te,min') is not None else v['Tmin'])-8;hi=max(v['Tmax'],v.get('Ts,max',v['Tmax']),r['t0'],v.get('Te,max') if v.get('Te,max') is not None else v['Tmax'])+8
        x0=85*s;x1=w-50*s;y0=105*s;y1=max(y0+100*s,h*.55)
        def x(t):return x0+(t-lo)/(hi-lo)*(x1-x0)
        for i in range(9):
            t=lo+(hi-lo)*i/8;xx=x(t);c.create_line(xx,y0,xx,y1,fill='#e4e9ef');text(xx,y1+18*s,f'{t:.0f}',font=small)
        c.create_line(x0,y1,x1,y1,fill='#708090');text((x0+x1)/2,y1+43*s,'Temperatura [°C]')
        vals=[('Aria minima',v['Tmin'],'#2874af'),('Aria massima',v['Tmax'],'#be5539'),('T0',r['t0'],'#707070')]
        if v.get('Te,min') is not None:vals.extend([('Riferimento minimo',v['Te,min'],'#12629b'),('Riferimento massimo',v['Te,max'],'#b43131')])
        for i,(label,t,col) in enumerate(vals):
            yy=y0+18*s+i*(y1-y0-35*s)/max(1,len(vals)-1);c.create_line(x(t),yy,x(r['t0']),yy,fill=col,width=3*s);c.create_oval(x(t)-4*s,yy-4*s,x(t)+4*s,yy+4*s,fill=col,outline=col);text(x0,yy-12*s,f'{label}: {fmt(t)} °C',anchor='w',font=small,fill=col)
        yy=y1+85*s
        if r['mode']=='Ponti':
            text(x0,yy,'Differenziale lineare equivalente sull’impalcato',anchor='w',font=title)
            # Two distinct profiles; zero average isolates the differential component.
            for i,(lab,dt,col) in enumerate([('Riscaldamento',v['ΔTM,heat'],'#ba402a'),('Raffreddamento',-v['ΔTM,cool'],'#276cb1')]):
                xx=x0+i*(x1-x0)/2;top=yy+35*s;bottom=min(h-50*s,top+100*s);cw=90*s
                c.create_rectangle(xx,top,xx+cw,bottom,outline='#75889a',fill='#edf1f5');cx=xx+cw/2;offset=min(35*s,abs(dt)*s)
                c.create_line(cx+(offset if dt>0 else -offset),top,cx-(offset if dt>0 else -offset),bottom,fill=col,width=3*s);text(xx+cw+12*s,(top+bottom)/2,f'{lab}\nΔT = {fmt(dt)} °C',anchor='w',font=small,fill=col)
        else:text(x0,yy,'Confronto delle temperature limite\nNessun profilo di trasmissione del calore nella parete.' if r['mode']=='Industriale' else 'Variazione uniforme semplificata NTC\nL’incremento solare è un parametro separato.',anchor='nw',width=x1-x0,font=title)
    def ensure(self):self.recalc();return self.result is not None
    def save(self):
        path=filedialog.asksaveasfilename(defaultextension='.termica',filetypes=[('Dati temperatura','*.termica')])
        if path:Path(path).write_text(json.dumps({'version':1,'parameters':self.parameters()},ensure_ascii=False,indent=2),encoding='utf-8')
    def load(self):
        path=filedialog.askopenfilename(filetypes=[('Dati temperatura','*.termica'),('JSON','*.json')])
        if not path:return
        try:
            data=json.loads(Path(path).read_text(encoding='utf-8'));p=data['parameters'];candidate=DEFAULT|p;calculate(candidate)
            self.loading=True
            for k,v in candidate.items():
                if k in self.vars:self.vars[k].set(v)
            self.loading=False;self.recalc()
        except (ValueError,KeyError,OSError,TypeError) as e:self.loading=False;messagebox.showerror('Apertura dati',str(e))
    def export(self):
        if not self.ensure():return
        path=filedialog.asksaveasfilename(defaultextension='.csv',filetypes=[('CSV','*.csv')])
        if path:
            with open(path,'w',newline='',encoding='utf-8-sig') as f:
                writer=csv.writer(f,delimiter=';');writer.writerow(['Grandezza','Valore','Unità','Tipo','Nota'])
                for r in self.result['rows']:writer.writerow([r['key']+' — '+r['name'],fmt(r['value']),r['unit'],r['status'],r['note']])
                if self.result['combinations']:
                    writer.writerow([]);writer.writerow(['Caso','Uniforme [°C]','Differenziale [°C]'])
                    for n,u,g in self.result['combinations']:writer.writerow([n,fmt(u),fmt(g)])
    def report(self):
        if not self.ensure():return
        path=filedialog.asksaveasfilename(defaultextension='.docx',filetypes=[('Relazione Word','*.docx')])
        if path:
            try:
                from relazione import create_report
                create_report(path,self.parameters());messagebox.showinfo('Relazione','Relazione creata.\n'+path)
            except OSError as e:messagebox.showerror('Relazione',str(e))
if __name__=='__main__' and '--verify-standard' in sys.argv:
    from verifica_standard import check
    check(sys.argv[sys.argv.index('--verify-standard')+1])
    sys.exit(0)
if __name__=='__main__':
    high_dpi();root=tk.Tk();app=App(root)
    if '--smoke-test' in sys.argv:root.after(1800,root.destroy)
    root.mainloop()
