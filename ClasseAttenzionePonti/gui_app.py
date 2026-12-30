from standard_comune import FixedInputPane, standardizza
# -*- coding: utf-8 -*-
"""Classe di attenzione dei ponti esistenti - Istruzioni Operative LG Ponti ANSFISA 2025, Cap. 4."""
import json, math, os, re, sys, tkinter as tk
from tkinter import ttk, messagebox, filedialog
import calc_engine as ce
from calc_engine import calculate, DEFAULT_INPUTS, InputError
from campi import SEZIONI, CAMPI, PRESUMIBILI, campi_attivi, guida_difettosita
from versione import VERSIONE

BG = '#f4f6f9'; HEADER = '#10233a'; ACCENT = '#1a4d7a'; OK = '#0a7a2a'; NO = '#b30000'
AUTORE = 'Ing. Febbo Marco'
ESTENSIONE = '.cdap'
TITOLO = 'Classe di attenzione dei ponti'
NORMA = 'Istruzioni Operative LG Ponti ANSFISA 2025'
# Colori delle classi come nelle figure delle Istruzioni Operative
COLORI = {'Alta': '#ff8b8b', 'Medio-Alta': '#ffc000', 'Media': '#ffe699', 'Medio-Bassa': '#c6e0b4', 'Bassa': '#a9d08e'}


def resource_path(*parts):
    base = getattr(sys, '_MEIPASS', None) or os.path.dirname(os.path.abspath(__file__))
    return os.path.join(base, *parts)


def fmt(v, dec=2):
    if v is None:
        return ''
    if isinstance(v, float) and v.is_integer() and dec == 0:
        return str(int(v))
    if isinstance(v, (int, float)) and not isinstance(v, bool):
        return format(v, '.10g').replace('.', ',')
    return str(v)


# Campi con numeri grandi: qui "25.000" è letto con il punto delle migliaia (25 000)
MIGLIAIA = ('tgm', 'veicoli_commerciali', 'bacino', 'n_campate', 'campate_meccanismo',
            'anno_costruzione', 'anno_intervento', 'anno_progetto')


def parse(s, migliaia=False):
    """Numero scritto all'italiana. Con la virgola il punto è sempre separatore delle migliaia;
    senza virgola il punto è decimale, salvo nei campi MIGLIAIA con gruppi di tre cifre (25.000)."""
    t = str(s).strip().replace(' ', '').replace(' ', '')
    if ',' in t:
        t = t.replace('.', '').replace(',', '.')
    elif migliaia and re.fullmatch(r'[+-]?\d{1,3}(\.\d{3})+', t):
        t = t.replace('.', '')
    return float(t)


def enable_dpi():
    try:
        import ctypes
        ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID('Marco.ClasseAttenzionePonti.1')
    except (AttributeError, OSError):
        pass
    try:
        import ctypes
        fn = ctypes.windll.user32.SetProcessDpiAwarenessContext
        fn.argtypes = [ctypes.c_void_p]; fn.restype = ctypes.c_bool
        if fn(ctypes.c_void_p(-4)):
            return
    except Exception:
        pass
    try:
        import ctypes
        ctypes.windll.shcore.SetProcessDpiAwareness(1)
    except Exception:
        pass


def add_logo(window, head):
    window._logo = tk.PhotoImage(file=resource_path('assets', 'logo.png'))
    tk.Label(head, image=window._logo, bg=HEADER).pack(side='left', padx=(0, 12))
    try:
        window.iconbitmap(resource_path('assets', 'icona.ico'))
    except tk.TclError:
        pass


class App(tk.Tk):
    def __init__(self):
        super().__init__()
        self.vars = {}; self.entries = {}; self.checks = {}; self.presunti = {}; self.guide = {}; self.scale = 1.
        self.res = None; self._pending = None; self._loading = True
        self.title(TITOLO); self.geometry('1440x880'); self.minsize(1040, 680); self.configure(bg=BG)
        self.tk.call('tk', 'scaling', self.winfo_fpixels('1i') / 72)
        self.option_add('*Font', ('Segoe UI', 10))
        style = ttk.Style(self); style.theme_use('clam')
        style.configure('.', font=('Segoe UI', 10), background=BG); style.configure('TFrame', background=BG)
        style.configure('TLabel', background=BG); style.configure('TLabelframe', background=BG)
        style.configure('TLabelframe.Label', background=BG, foreground=ACCENT)
        self._build_menu(); self._build(); self.load_defaults()
        from adattamento_monitor import MonitorAdapter
        self.monitor_adapter = MonitorAdapter(self)
        standardizza(self)

    # ---------------------------------------------------------------- costruzione
    def _build_menu(self):
        menubar = tk.Menu(self)
        mf = tk.Menu(menubar, tearoff=0)
        mf.add_command(label='Apri dati...', command=self.open); mf.add_command(label='Salva dati...', command=self.save)
        mf.add_command(label='Relazione Word...', command=self.report); mf.add_separator()
        mf.add_command(label='Esci', command=self.destroy); menubar.add_cascade(label='File', menu=mf)
        mc = tk.Menu(menubar, tearoff=0); mc.add_command(label='Calcola', command=self.recalc)
        menubar.add_cascade(label='Calcolo', menu=mc)
        mh = tk.Menu(menubar, tearoff=0)
        mh.add_command(label='Informazioni', command=lambda: messagebox.showinfo(
            'Informazioni', f'{TITOLO}\nVersione {VERSIONE}\n\n{NORMA}, Cap. 4\n\n{AUTORE}', parent=self))
        menubar.add_cascade(label='?', menu=mh)
        self.configure(menu=menubar)

    def _build(self):
        head = tk.Frame(self, bg=HEADER, padx=12, pady=4); head.pack(fill='x')
        add_logo(self, head)
        tk.Label(head, text=TITOLO, bg=HEADER, fg='white', font=('Segoe UI Semibold', 12)).pack(side='left')
        tk.Label(head, text='   |   ' + NORMA + '   |   ' + AUTORE, bg=HEADER, fg='#c8d8ea',
                 font=('Segoe UI', 10, 'italic')).pack(side='left')
        bar = ttk.Frame(self, padding=(10, 7)); bar.pack(fill='x')
        ttk.Button(bar, text='Calcola', command=self.recalc).pack(side='left', padx=(0, 8))
        ttk.Button(bar, text='Salva dati', command=self.save).pack(side='left', padx=(0, 8))
        ttk.Button(bar, text='Apri dati', command=self.open).pack(side='left', padx=(0, 8))
        ttk.Button(bar, text='Relazione Word', command=self.report).pack(side='left')
        pane = FixedInputPane(self); self.input_pane = pane; pane.pack(fill='both', expand=True, padx=10, pady=(0, 8))
        lf = ttk.Frame(pane); rf = ttk.Frame(pane); pane.add(lf, weight=0); pane.add(rf, weight=1)
        canv = tk.Canvas(lf, bg=BG, width=535, highlightthickness=0); self.input_canvas = canv
        sb = ttk.Scrollbar(lf, orient='vertical', command=canv.yview)
        inner = ttk.Frame(canv, padding=6); win = canv.create_window((0, 0), window=inner, anchor='nw')
        canv.configure(yscrollcommand=sb.set)
        inner.bind('<Configure>', lambda e: canv.configure(scrollregion=canv.bbox('all')))
        canv.bind('<Configure>', lambda e: canv.itemconfigure(win, width=e.width))
        canv.pack(side='left', fill='both', expand=True); sb.pack(side='right', fill='y'); self._inputs(inner)
        self.nb = ttk.Notebook(rf); self.nb.pack(fill='both', expand=True)
        self._summary_tab(); self._path_tab()
        self.status = tk.StringVar(value='Pronto')
        ttk.Label(self, textvariable=self.status, relief='sunken', anchor='w', padding=(8, 3)).pack(fill='x')
        self.bind('<F5>', lambda e: self.recalc())
        self.bind('<MouseWheel>', self.scroll_inputs)

    def scroll_inputs(self, event):
        widget = self.winfo_containing(event.x_root, event.y_root)
        while widget:
            if widget is self.input_canvas or widget is getattr(self, 'tree', None):
                widget.yview_scroll(-int(event.delta / 120), 'units'); return 'break'
            widget = getattr(widget, 'master', None)

    def _row(self, p, row, key, label, unit, kind, values):
        ttk.Label(p, text=label, wraplength=215).grid(row=row, column=0, sticky='w', padx=(3, 4), pady=2)
        if kind == 'si':
            v = tk.BooleanVar()
            w = tk.Checkbutton(p, variable=v, bg=BG, activebackground=BG, anchor='w', font=('Segoe UI', 10))
            w.grid(row=row, column=1, sticky='w', pady=2); self.checks[key] = w
        else:
            v = tk.StringVar()
            if kind == 'scelta':
                w = ttk.Combobox(p, textvariable=v, values=values, state='readonly', width=1)
            else:
                w = tk.Entry(p, textvariable=v, width=1, justify='left', font=('Segoe UI', 10), relief='flat', bd=0,
                             highlightthickness=1, highlightbackground='#a6a6a6', highlightcolor=ACCENT,
                             selectbackground='#c8def4', selectforeground='#10233a',
                             disabledbackground='#e4e8ee', disabledforeground='#8a94a3')
            w.grid(row=row, column=1, sticky='ew', pady=2); self.entries[key] = w
        p.columnconfigure(1, minsize=115)
        ttk.Label(p, text=unit, width=8).grid(row=row, column=2, sticky='w', padx=(6, 0))
        if key in PRESUMIBILI:
            pv = tk.BooleanVar()
            tk.Checkbutton(p, variable=pv, bg=BG, activebackground=BG, font=('Segoe UI', 9),
                           command=self._edited).grid(row=row, column=3, sticky='w')
            self.presunti[key] = pv
        self.vars[key] = v; v.trace_add('write', self._edited)

    def _inputs(self, p):
        r = 0
        ttk.Label(p, text='Valori in grigio non usati. Ultima colonna: parametro presunto (Istr. Op. 4.1.3).',
                  foreground='#5b6675', wraplength=480).grid(row=r, column=0, columnspan=4, sticky='w'); r += 1
        for titolo, campi in SEZIONI:
            ttk.Label(p, text=titolo, foreground=ACCENT, font=('Segoe UI', 10, 'bold')).grid(
                row=r, column=0, columnspan=3, sticky='w', pady=(10, 4))
            if any(k in PRESUMIBILI for k, *_ in campi):
                ttk.Label(p, text='pres.', foreground='#5b6675', font=('Segoe UI', 8)).grid(row=r, column=3, sticky='sw')
            r += 1
            for k, etichetta, unita, tipo, valori in campi:
                self._row(p, r, k, etichetta, unita, tipo, valori); r += 1
                if k in ('difettosita', 'difettosita_sismica'):          # guida alla scelta (Tab. 4.5, 4.14)
                    lab = ttk.Label(p, text='', foreground='#5b6675', wraplength=470, justify='left',
                                    font=('Segoe UI', 9))
                    lab.grid(row=r, column=0, columnspan=4, sticky='w', padx=(12, 0), pady=(0, 4))
                    self.guide[k] = lab; r += 1
        p.columnconfigure(0, weight=0); p.columnconfigure(1, weight=1)

    def _summary_tab(self):
        tab = ttk.Frame(self.nb, padding=10); self.nb.add(tab, text='Classi di attenzione')
        top = ttk.Labelframe(tab, text='CdA complessiva del ponte (§4.6, Tab. 4.28)', padding=10); top.pack(fill='x')
        self.lbl_tot = tk.Label(top, text='—', font=('Segoe UI', 20, 'bold'), bg='white', padx=20, pady=10, width=14)
        self.lbl_tot.pack(side='left')
        self.lbl_nome = ttk.Label(top, text='', font=('Segoe UI', 11, 'bold'), foreground=ACCENT, wraplength=520)
        self.lbl_nome.pack(side='left', padx=18, anchor='w')
        box = ttk.Labelframe(tab, text='Classi per rischio (§4.2-§4.5)', padding=10); box.pack(fill='x', pady=(10, 0))
        heads = ('Rischio', 'Pericolosità', 'Vulnerabilità', 'Esposizione', 'CdA')
        for j, h in enumerate(heads):
            ttk.Label(box, text=h, font=('Segoe UI', 10, 'bold')).grid(row=0, column=j, sticky='w', padx=6, pady=(0, 4))
        self.cells = {}
        righe = [('strutturale', 'Strutturale e fondazionale'), ('sismica', 'Sismico'), ('frane', 'Frane'),
                 ('idraulica', 'Idraulico'), ('idraulica_frane', 'Idraulico e frane (Tab. 4.29)')]
        for i, (k, t) in enumerate(righe, start=1):
            ttk.Label(box, text=t, wraplength=200).grid(row=i, column=0, sticky='w', padx=6, pady=3)
            for j, col in enumerate(('P', 'V', 'E', 'CdA'), start=1):
                lab = tk.Label(box, text='—', bg='white', width=12, relief='flat', font=('Segoe UI', 10,
                               'bold' if col == 'CdA' else 'normal'))
                lab.grid(row=i, column=j, sticky='ew', padx=4, pady=3); self.cells[(k, col)] = lab
        box.columnconfigure(0, minsize=210)
        for j in range(1, 5):
            box.columnconfigure(j, weight=1)
        ttk.Label(box, text='Per frane e idraulica la pericolosità è detta suscettibilità (§4.4.1, §4.5).',
                  foreground='#5b6675').grid(row=6, column=0, columnspan=5, sticky='w', padx=6, pady=(6, 0))
        self.lbl_idr = ttk.Label(tab, text='', foreground='#5b6675', wraplength=760)
        self.lbl_idr.pack(anchor='w', pady=(6, 0))
        nb = ttk.Labelframe(tab, text='Avvisi e parametri presunti', padding=10); nb.pack(fill='both', expand=True, pady=(10, 0))
        self.lbl_avvisi = ttk.Label(nb, text='', justify='left', wraplength=760); self.lbl_avvisi.pack(anchor='w')

    def _path_tab(self):
        tab = ttk.Frame(self.nb, padding=10); self.nb.add(tab, text='Percorso logico')
        self.tree = ttk.Treeview(tab, columns=('esito', 'rif'), show='tree headings')
        self.tree.heading('#0', text='Passaggio'); self.tree.heading('esito', text='Esito')
        self.tree.heading('rif', text='Riferimento')
        self.tree.column('#0', width=420, stretch=True); self.tree.column('esito', width=170, stretch=False)
        self.tree.column('rif', width=190, stretch=False)
        sb = ttk.Scrollbar(tab, orient='vertical', command=self.tree.yview); self.tree.configure(yscrollcommand=sb.set)
        self.tree.pack(side='left', fill='both', expand=True); sb.pack(side='right', fill='y')

    # ---------------------------------------------------------------- dati
    def values(self):
        out = {}
        for k, v in self.vars.items():
            tipo = CAMPI[k][2]
            if tipo == 'si':
                out[k] = bool(v.get())
            elif tipo in ('num', 'int'):
                out[k] = parse(v.get(), k in MIGLIAIA)
                if not math.isfinite(out[k]):
                    raise InputError(f'Valore non finito: {CAMPI[k][0]}')
            else:
                out[k] = v.get()
        out['presunti'] = [k for k, pv in self.presunti.items() if pv.get()]
        return out

    def _set(self, data):
        self._loading = True
        try:
            for k, v in data.items():
                if k == 'presunti':
                    for kk, pv in self.presunti.items():
                        pv.set(kk in (v or []))
                elif k in self.vars:
                    tipo = CAMPI[k][2]
                    if tipo == 'si':
                        self.vars[k].set(bool(v) if not isinstance(v, str) else v.lower() in ('1', 'true', 'si', 'sì'))
                    elif tipo in ('num', 'int'):
                        self.vars[k].set(fmt(float(v) if not isinstance(v, str) else parse(v, k in MIGLIAIA)))
                    else:
                        self.vars[k].set(v)
        finally:
            self._loading = False

    def load_defaults(self):
        self._set(DEFAULT_INPUTS); self.recalc(False)

    def _edited(self, *args):
        if self._loading:
            return
        if self._pending:
            self.after_cancel(self._pending)
        self.status.set('Aggiornamento in corso…')
        self._pending = self.after(300, lambda: self.recalc(False))

    def _aggiorna_stati(self):
        try:
            v = {k: (bool(x.get()) if CAMPI[k][2] == 'si' else x.get()) for k, x in self.vars.items()}
        except tk.TclError:
            return
        off = campi_attivi(v)
        for k, lab in self.guide.items():
            lab.configure(text=guida_difettosita(k, v.get(k)))
        for k in self.vars:
            w = self.entries.get(k) or self.checks.get(k)
            if isinstance(w, ttk.Combobox):
                w.configure(state='disabled' if k in off else 'readonly')
            else:
                w.configure(state='disabled' if k in off else 'normal')

    def recalc(self, show_errors=True):
        if self._pending:
            self.after_cancel(self._pending)
        self._pending = None
        self._aggiorna_stati()
        try:
            values = self.values()
            self.res = calculate(values)
        except (ValueError, InputError, OverflowError, ZeroDivisionError) as ex:
            self.res = None
            self.lbl_tot.configure(text='—', bg='white'); self.lbl_nome.configure(text='Dati incompleti o non validi',
                                                                                foreground=NO)
            for lab in self.cells.values():
                lab.configure(text='—', bg='white')
            self.tree.delete(*self.tree.get_children()); self.lbl_avvisi.configure(text=''); self.lbl_idr.configure(text='')
            self.status.set('Dati da correggere: ' + str(ex))
            if show_errors:
                messagebox.showerror('Errore nei dati', str(ex), parent=self)
            return
        self.status.set('Calcolo aggiornato'); self.draw()

    def draw(self):
        """Aggiorna la sintesi e il percorso logico (chiamato anche dall'adattatore monitor)."""
        style = ttk.Style(self)
        style.configure('Treeview', font=('Segoe UI', -max(8, round(13.333 * self.scale))),
                        rowheight=round(22 * self.scale))
        style.configure('Treeview.Heading', font=('Segoe UI', -max(8, round(13.333 * self.scale)), 'bold'))
        r = self.res
        if not r:
            return
        tot = r['CdA_complessiva']
        self.lbl_tot.configure(text=tot.upper(), bg=COLORI[tot])
        self.lbl_nome.configure(text=self.vars['nome_opera'].get(), foreground=ACCENT)
        for k in ('strutturale', 'sismica', 'frane', 'idraulica'):
            d = r[k]
            for col in ('P', 'V', 'E', 'CdA'):
                val = d.get(col)
                txt = ce.nome(val) if isinstance(val, int) else '—'
                if k == 'idraulica' and col != 'CdA':
                    txt = '—'
                self.cells[(k, col)].configure(text=txt, bg=COLORI.get(txt, 'white'))
        for col in ('P', 'V', 'E'):
            self.cells[('idraulica_frane', col)].configure(text='', bg=BG)
        f = r['CdA_idraulica_frane']; self.cells[('idraulica_frane', 'CdA')].configure(text=f, bg=COLORI[f])
        idr = r['idraulica']
        if idr.get('assente'):
            self.lbl_idr.configure(text='Idraulica: nessuna interferenza con corsi d\'acqua, CdA Bassa (Istr. Op. 4.5.1).')
        else:
            self.lbl_idr.configure(text=f'Idraulica: CdA per sormonto {ce.nome(idr["sormonto"])}, per fenomeni erosivi '
                                        f'{ce.nome(idr["erosione"])}; vale la più elevata (§4.5.4). '
                                        'Dettaglio nel percorso logico.')
        righe = list(r['avvisi'])
        if r['presunti']:
            righe.append('Presunti: ' + '; '.join(CAMPI[k][0] for k in r['presunti']))
        if _bool_in(self, 'frane_assenti'):
            righe.append('Rischio frane ritenuto assente: CdA frane Bassa (Istr. Op. 4.4.2.2).')
        self.lbl_avvisi.configure(text='\n'.join('• ' + x for x in righe) if righe else 'Nessuno.')
        self.tree.delete(*self.tree.get_children())
        titoli = {'strutturale': 'CdA strutturale e fondazionale (§4.2)', 'sismica': 'CdA sismica (§4.3)',
                  'frane': 'CdA frane (§4.4)', 'idraulica': 'CdA idraulica (§4.5)'}
        for k, t in titoli.items():
            node = self.tree.insert('', 'end', text=t, values=(ce.nome(r[k]['CdA']), ''), open=True)
            for voce, esito, rif in r[k]['passi']:
                self.tree.insert(node, 'end', text=voce, values=(esito, rif))
        node = self.tree.insert('', 'end', text='CdA complessiva (§4.6)', values=(tot, ''), open=True)
        self.tree.insert(node, 'end', text='CdA idraulica e frane', values=(r['CdA_idraulica_frane'], 'Tab. 4.29'))
        self.tree.insert(node, 'end', text='CdA complessiva', values=(tot, 'Tab. 4.28'))

    # ---------------------------------------------------------------- file
    def report(self):
        self.recalc()
        if not self.res:
            return
        nome = (self.vars['nome_opera'].get() or 'ponte').strip()
        nome = ''.join(ch for ch in nome if ch not in '\\/:*?"<>|')
        path = filedialog.asksaveasfilename(parent=self, defaultextension='.docx',
                                            initialfile=f'Classe di attenzione - {nome}.docx',
                                            filetypes=[('Relazione Word', '*.docx')])
        if path:
            try:
                from relazione import export_report
                export_report(path, self.values(), self.res)
                messagebox.showinfo('Relazione', 'Relazione Word creata.', parent=self)
            except OSError as exc:
                messagebox.showerror('Relazione', str(exc), parent=self)

    def save(self):
        p = filedialog.asksaveasfilename(parent=self, defaultextension=ESTENSIONE,
                                         filetypes=[('Dati classe di attenzione', '*' + ESTENSIONE)])
        if p:
            data = {k: (bool(v.get()) if CAMPI[k][2] == 'si' else v.get()) for k, v in self.vars.items()}
            data['presunti'] = [k for k, pv in self.presunti.items() if pv.get()]
            with open(p, 'w', encoding='utf-8') as f:
                json.dump({'programma': 'ClasseAttenzionePonti', 'versione': VERSIONE, 'input': data}, f,
                          ensure_ascii=False, indent=2)
            self.status.set('Dati salvati: ' + os.path.basename(p))

    def open(self):
        path = filedialog.askopenfilename(parent=self, filetypes=[('Dati classe di attenzione', '*' + ESTENSIONE),
                                                                  ('Tutti i file', '*.*')])
        if not path:
            return
        try:
            with open(path, encoding='utf-8') as f:
                d = json.load(f)
            data = {**DEFAULT_INPUTS, **d.get('input', {})}
            self._set(data)
        except (OSError, ValueError, InputError) as ex:
            messagebox.showerror('Apri dati', str(ex), parent=self)
        self.recalc(False)


def _bool_in(app, k):
    try:
        return bool(app.vars[k].get())
    except (KeyError, tk.TclError):
        return False


if __name__ == '__main__' and '--verify-standard' in sys.argv:
    from verifica_standard import check
    check(sys.argv[sys.argv.index('--verify-standard') + 1])
    sys.exit(0)
if __name__ == '__main__':
    if '--self-test' in sys.argv:
        from verifica_programma import run
        output = run()
        from pathlib import Path
        Path(sys.argv[sys.argv.index('--self-test') + 1]).write_text(json.dumps(output, ensure_ascii=False, indent=2),
                                                                     encoding='utf-8')
        sys.exit(0)
    enable_dpi(); app = App()
    if '--smoke-test' in sys.argv:
        app.update(); assert app.res is not None; app.after(500, app.destroy)
    app.mainloop()
