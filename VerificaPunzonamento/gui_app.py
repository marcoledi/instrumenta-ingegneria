# -*- coding: utf-8 -*-
"""
gui_app.py
Applicazione desktop standalone (Tkinter, solo libreria standard) per la
verifica a punzonamento di solette e platee in c.a. secondo UNI EN 1992-1-1:2024.

Struttura (stessa impostazione grafica dell'app di verifica a taglio)
  • a sinistra    DATI DI INPUT
  • a destra      schede: SCHEMA (pianta e sezione) · VERIFICA SENZA ARMATURA ·
                  VERIFICA CON ARMATURA
  • salvataggio e riapertura dei dati in file .vpun (testo JSON)
  • esportazione dei risultati in CSV e della relazione di calcolo in Word

Avvio:  python gui_app.py
Build:  pyinstaller VerificaPunzonamento.spec
"""
from standard_comune import FixedInputPane,standardizza
import ctypes
import csv
import json
import os
import sys
import traceback
from datetime import datetime

import tkinter as tk
from tkinter import ttk, messagebox, filedialog, font as tkfont

import campi
import norme
import schema
from campi import fmt, fmt_auto, fmt_input, parse_number
from calc_engine import calculate, DEFAULT_INPUTS, InputError
from pannello_esito import barre_esito, riga

COL_BG = "#f4f6f9"
COL_HEADER = "#10233a"
COL_ACCENT = "#1a4d7a"
COL_OK = "#0a7a2a"
COL_NO = "#b30000"
COL_NA = "#6f7782"
COL_STUD = "#b36b00"
COL_COLONNA = "#c9d3df"
COL_SOLETTA = "#eef1f5"


# ---------------------------------------------------------------------------
# Alta risoluzione: rende l'applicazione "DPI aware" su Windows, evitando
# l'ingrandimento sfocato operato dal sistema operativo.
# ---------------------------------------------------------------------------
def abilita_alta_risoluzione():
    if sys.platform != "win32":
        return
    try:                                        # Windows 10 1703+ (per monitor v2)
        set_dpi = ctypes.windll.user32.SetProcessDpiAwarenessContext
        set_dpi.argtypes = [ctypes.c_void_p]
        set_dpi.restype = ctypes.c_bool
        if set_dpi(ctypes.c_void_p(-4)):
            return
    except Exception:
        pass
    try:                                        # Windows 8.1+
        ctypes.windll.shcore.SetProcessDpiAwareness(1)
        return
    except Exception:
        pass
    try:                                        # Windows 7+
        ctypes.windll.user32.SetProcessDPIAware()
    except Exception:
        pass


class ScrollFrame(ttk.Frame):
    """Contenitore con barra di scorrimento verticale e rotellina del mouse."""

    def __init__(self, parent, **kw):
        super().__init__(parent, **kw)
        self.canvas = tk.Canvas(self, highlightthickness=0, background=COL_BG)
        self.scroll = ttk.Scrollbar(self, orient=tk.VERTICAL, command=self.canvas.yview)
        self.inner = ttk.Frame(self.canvas, padding=(2, 2))
        self._win = self.canvas.create_window((0, 0), window=self.inner, anchor="nw")
        self.canvas.configure(yscrollcommand=self.scroll.set)
        self.canvas.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        self.scroll.pack(side=tk.RIGHT, fill=tk.Y)
        self.inner.bind("<Configure>", self._on_inner)
        self.canvas.bind("<Configure>", self._on_canvas)
        for w in (self.canvas, self.inner):
            w.bind("<Enter>", lambda e: self.canvas.bind_all("<MouseWheel>", self._wheel))
            w.bind("<Leave>", lambda e: self.canvas.unbind_all("<MouseWheel>"))

    def _on_inner(self, _e=None):
        self.canvas.configure(scrollregion=self.canvas.bbox("all"))

    def _on_canvas(self, e):
        self.canvas.itemconfigure(self._win, width=e.width)

    def _wheel(self, event):
        self.canvas.yview_scroll(int(-1 * (event.delta / 120)), "units")


class PunzonamentoApp(tk.Tk):
    def __init__(self):
        super().__init__()
        self.input_vars = {}
        self.input_rows = {}              # chiave -> (etichetta, widget, unita) per la visibilità
        self._images = {}                 # riferimenti alle PhotoImage (necessari)
        self._last_result = None
        self._last_inputs = {}
        self._file_corrente = None
        self._dirty = False
        self._plan_zoom=1.;self._plan_pan=(0.,0.);self._pan_start=None

        self._setup_scaling()
        self._setup_icon()
        self.title(self._titolo_finestra())
        self.geometry("1320x860")
        self.minsize(800, 540)
        self.configure(background=COL_BG)

        self._build_style()
        self._build_menu()
        self._build_layout()
        self._carica_valori(DEFAULT_INPUTS)
        self._dirty = False
        self.title(self._titolo_finestra())
        self.protocol("WM_DELETE_WINDOW", self._on_close)
        self.bind("<F5>", lambda e: self._recalculate())
        self.bind("<Control-s>", lambda e: self._salva_progetto())
        self.bind("<Control-o>", lambda e: self._apri_progetto())
        self.update_idletasks()
        from adattamento_monitor import AdattamentoPunzonamento
        self.monitor_adapter=AdattamentoPunzonamento(self)
        standardizza(self)

    # ------------------------------------------------------------------ setup
    def _setup_scaling(self):
        """Adegua caratteri e immagini alla densità di pixel dello schermo."""
        try:
            dpi = self.winfo_fpixels("1i")
        except tk.TclError:
            dpi = 96.0
        self.scala = max(1.0, dpi / 96.0)
        self.tk.call("tk", "scaling", max(1.0, dpi / 72.0))
        self.hidpi = self.scala >= 1.35
        base = 10
        for nome, size in (("TkDefaultFont", base), ("TkTextFont", base),
                           ("TkMenuFont", base), ("TkHeadingFont", base),
                           ("TkTooltipFont", base - 1), ("TkFixedFont", base)):
            try:
                f = tkfont.nametofont(nome)
                f.configure(family="Segoe UI" if sys.platform == "win32" else f.actual("family"),
                            size=size)
            except tk.TclError:
                pass

    def _setup_icon(self):
        ico = campi.resource_path("assets", "icona.ico")
        png = campi.resource_path("assets", "icona.png")
        try:
            if sys.platform == "win32" and os.path.isfile(ico):
                self.iconbitmap(default=ico)
            elif os.path.isfile(png):
                self._images["icon"] = tk.PhotoImage(file=png)
                self.iconphoto(True, self._images["icon"])
        except tk.TclError:
            pass

    def _build_style(self):
        style = ttk.Style(self)
        try:
            style.theme_use("clam")
        except tk.TclError:
            pass
        style.configure(".", background=COL_BG, font=("Segoe UI", 10))
        style.configure("Input.TEntry",padding=(8,3))
        style.configure("Input.TCombobox",padding=(8,3))
        style.configure("TFrame", background=COL_BG)
        style.configure("TLabel", background=COL_BG)
        style.configure("TLabelframe", background=COL_BG)
        style.configure("TLabelframe.Label", background=COL_BG, foreground=COL_ACCENT,
                        font=("Segoe UI", 10, "bold"))
        style.configure("Header.TFrame", background=COL_HEADER)
        style.configure("HeaderTitle.TLabel", background=COL_HEADER, foreground="white",
                        font=("Segoe UI Semibold", 12))
        style.configure("HeaderAuthor.TLabel", background=COL_HEADER, foreground="#c8d8ea",
                        font=("Segoe UI", 10, "italic"))
        style.configure("HeaderSub.TLabel", background=COL_HEADER, foreground="#93a9c2",
                        font=("Segoe UI", 9))
        style.configure("Section.TLabel", foreground=COL_ACCENT,
                        font=("Segoe UI", 10, "bold"))
        style.configure("Ref.TLabel", foreground="#5a6675", font=("Segoe UI", 9, "italic"))
        style.configure("Value.TLabel", font=("Segoe UI", 10))
        style.configure("Big.TLabel", font=("Segoe UI", 12, "bold"))
        style.configure("OK.TLabel", foreground=COL_OK, font=("Segoe UI", 12, "bold"))
        style.configure("NonOK.TLabel", foreground=COL_NO, font=("Segoe UI", 12, "bold"))
        style.configure("Toolbar.TButton", padding=(10, 5))
        style.configure("Treeview", rowheight=int(26 * min(self.scala, 1.6)),
                        font=("Segoe UI", 10))
        style.configure("Treeview.Heading", font=("Segoe UI", 10, "bold"))
        style.configure("TNotebook.Tab", padding=(14, 7), font=("Segoe UI", 10))

    def _build_menu(self):
        menubar = tk.Menu(self)
        m_file = tk.Menu(menubar, tearoff=0)
        m_file.add_command(label="Apri dati…", accelerator="Ctrl+O",
                           command=self._apri_progetto)
        m_file.add_command(label="Salva dati", accelerator="Ctrl+S",
                           command=self._salva_progetto)
        m_file.add_command(label="Salva dati con nome…", command=self._salva_progetto_come)
        m_file.add_separator()
        m_file.add_command(label="Esporta risultati in CSV…", command=self._export_csv)
        m_file.add_command(label="Esporta relazione di calcolo in Word…",
                           command=self._export_word)
        m_file.add_separator()
        m_file.add_command(label="Esci", command=self._on_close)
        menubar.add_cascade(label="File", menu=m_file)

        m_calc = tk.Menu(menubar, tearoff=0)
        m_calc.add_command(label="Calcola", accelerator="F5", command=self._recalculate)
        m_calc.add_separator()
        m_calc.add_command(label="Ripristina valori iniziali",
                           command=self._ripristina_iniziali)
        menubar.add_cascade(label="Calcolo", menu=m_calc)

        m_help = tk.Menu(menubar, tearoff=0)
        m_help.add_command(label="Informazioni", command=self._info)
        menubar.add_cascade(label="?", menu=m_help)
        self.configure(menu=menubar)

    # ----------------------------------------------------------------- layout
    def _build_layout(self):
        self._build_header()

        toolbar = ttk.Frame(self, padding=(10, 8))
        toolbar.pack(side=tk.TOP, fill=tk.X)
        for testo, cmd in (("Calcola", self._recalculate),
                           ("Apri dati…", self._apri_progetto),
                           ("Salva dati", self._salva_progetto),
                           ("Esporta CSV", self._export_csv),
                           ("Relazione Word", self._export_word)):
            ttk.Button(toolbar, text=testo, style="Toolbar.TButton",
                       command=cmd).pack(side=tk.LEFT, padx=(0, 8))

        main = FixedInputPane(self)
        main.pack(fill=tk.BOTH, expand=True, padx=10, pady=(0, 6))
        self.main = main

        left = ScrollFrame(main)
        self.left_inputs=left
        self._build_inputs(left.inner)
        left.update_idletasks()
        # larghezza necessaria per mostrare interamente etichette, campi e unità
        self.larghezza_input = (left.inner.winfo_reqwidth()
                                + left.scroll.winfo_reqwidth() + int(16 * self.scala))
        left.configure(width=self.larghezza_input)
        left.canvas.configure(width=self.larghezza_input - left.scroll.winfo_reqwidth())
        main.add(left, weight=0)

        right = ttk.Frame(main)
        main.add(right, weight=1)
        self.after(120, lambda: self._posiziona_divisorio(self.larghezza_input))
        self.after(600, lambda: self._posiziona_divisorio(self.larghezza_input))
        self.notebook = ttk.Notebook(right)
        self.notebook.pack(fill=tk.BOTH, expand=True)
        self._build_tab_schema()
        self._build_tab_derivate()
        self._build_tab_senza_armatura()
        self._build_tab_con_armatura()

        self.status_var = tk.StringVar(value="Pronto")
        self.status_lbl = ttk.Label(self, textvariable=self.status_var, relief=tk.SUNKEN,
                                    anchor="w", padding=(8, 4))
        self.status_lbl.pack(side=tk.BOTTOM, fill=tk.X)

    def _posiziona_divisorio(self, x):
        try:
            self.main.sashpos(0, x)
        except tk.TclError:
            pass

    def _build_header(self):
        head = ttk.Frame(self, style="Header.TFrame", padding=(12, 4))
        head.pack(side=tk.TOP, fill=tk.X)
        logo = campi.resource_path("assets", "logo32.png")
        if os.path.isfile(logo):
            try:
                self._images["logo"] = tk.PhotoImage(file=logo)
                tk.Label(head, image=self._images["logo"], background=COL_HEADER,
                         borderwidth=0).pack(side=tk.LEFT, padx=(0, 10))
            except tk.TclError:
                pass
        ttk.Label(head, text="Verifica a punzonamento soletta/platea in c.a.",
                  style="HeaderTitle.TLabel").pack(side=tk.LEFT)
        ttk.Label(head, text="   |   " + campi.AUTORE,
                  style="HeaderAuthor.TLabel").pack(side=tk.LEFT)

    def _build_inputs(self, parent):
        ttk.Label(parent, text="DATI DI INPUT", style="Section.TLabel").grid(
            row=0, column=0, columnspan=3, sticky="w", pady=(4, 6), padx=4)

        r = 1
        for section_title, fields in campi.INPUT_SECTIONS:
            ttk.Label(parent, text=section_title, style="Section.TLabel").grid(
                row=r, column=0, columnspan=3, sticky="w", pady=(8, 1), padx=4)
            r += 1
            for key, label, unit, tipo, opzioni in fields:
                lbl = ttk.Label(parent, text=label)
                lbl.grid(row=r, column=0, sticky="w", padx=(6, 8), pady=0)
                var = tk.StringVar()
                if tipo == "scelta":
                    w = ttk.Combobox(parent, textvariable=var, values=opzioni,
                                     state="readonly", width=13, justify="left",style="Input.TCombobox")
                    w.bind("<<ComboboxSelected>>", self._on_scelta)
                else:
                    w = tk.Entry(parent, textvariable=var, width=13, justify="left",font=("Segoe UI",10),bd=0,highlightthickness=1,highlightbackground="#a6a6a6",highlightcolor="#a6a6a6",exportselection=False)
                    w.bind("<Return>", lambda e: self._recalculate(silenzioso=True))
                    w.bind("<FocusOut>", lambda e: self._recalculate(silenzioso=True))
                w.grid(row=r, column=1, sticky="ew", padx=4, pady=0)
                var.trace_add("write", lambda *_a: self._set_dirty())
                un = ttk.Label(parent, text=unit, width=5)
                un.grid(row=r, column=2, sticky="w")
                self.input_vars[key] = var
                self.input_rows[key] = (lbl, w, un)
                r += 1
        parent.columnconfigure(0, weight=1)
        parent.columnconfigure(1, weight=0)

    def _on_scelta(self, _event=None):
        self._aggiorna_visibilita()
        self._recalculate(silenzioso=True)

    def _aggiorna_visibilita(self):
        """Mostra/nasconde i campi che dipendono da altre scelte (es. Vfav solo per Platea)."""
        for key, (controllo, valori) in campi.CONDIZIONI_VISIBILITA.items():
            visibile = self.input_vars[controllo].get() in valori
            for widget in self.input_rows[key]:
                if visibile:
                    widget.grid()
                else:
                    widget.grid_remove()

        shape = self.input_vars['tipo_sez'].get()
        for key in ('Dc','cx','cy'):
            field = self.input_rows[key][1]
            field.grid()
            enabled = (key=='Dc' if shape=='Circolare' else key=='cx' if shape=='Quadrato' else key in ('cx','cy'))
            field.configure(state='normal' if enabled else 'disabled')
            for widget in (self.input_rows[key][0],self.input_rows[key][2]):widget.grid()

    # --------------------------------------------------------------- schede
    def _immagine_formula(self, parent, fid, pady=(0, 6)):
        """Inserisce l'immagine della formula (PNG generato da norme.py)."""
        path = campi.formula_image(fid, hidpi=self.hidpi)
        if not os.path.isfile(path):
            return None
        try:
            img = tk.PhotoImage(file=path)
        except tk.TclError:
            return None
        self._images[f"f_{fid}_{id(parent)}"] = img
        lbl = tk.Label(parent, image=img, background=COL_BG, borderwidth=0)
        lbl.pack(anchor="w", pady=pady, padx=2)
        return lbl

    def _blocco_formule(self, parent, titolo, formule):
        box = ttk.Labelframe(parent, text=titolo, padding=(10, 8))
        box.pack(fill=tk.X, pady=(0, 10))
        for f in formule:
            ttk.Label(box, text=f"{f['titolo']} — {f['riferimento']}",
                      style="Ref.TLabel").pack(anchor="w")
            self._immagine_formula(box, f["id"])

    def _tabella_valori(self, parent, titolo, righe, store):
        box=ttk.Labelframe(parent,text=titolo,padding=(8,6));box.pack(fill=tk.X,pady=(0,10));box.columnconfigure(0,weight=1)
        style=ttk.Style(self)
        for name,color in [('RowEven.TLabel','#e8eff6'),('RowOdd.TLabel','#ffffff')]:style.configure(name,background=color,padding=(7,4))
        for i,(key,label,unit,dec,nota) in enumerate(righe):
            st='RowEven.TLabel' if i%2==0 else 'RowOdd.TLabel'
            ttk.Label(box,text=label,style=st).grid(row=i,column=0,sticky='nsew',pady=(0,1))
            v=ttk.Label(box,text='—',style=st,anchor='e',width=14,foreground=COL_ACCENT);v.grid(row=i,column=1,sticky='nsew',pady=(0,1))
            ttk.Label(box,text=unit,width=6,style=st).grid(row=i,column=2,sticky='nsew',pady=(0,1))
            store[key]=(v,dec)
        return box

    def _build_tab_schema(self):
        tab = ttk.Frame(self.notebook, padding=8)
        self.notebook.add(tab, text="SCHEMA")
        self.lbl_schema_info = ttk.Label(tab, text="", style="Ref.TLabel", justify="left")

        self._wrap_dinamico(self.lbl_schema_info, tab, 24)

        box_p = ttk.Labelframe(tab, text="Pianta", padding=(8, 6))
        box_p.pack(fill=tk.BOTH, expand=True, pady=(0, 8))
        tools=ttk.Frame(box_p);tools.pack(fill=tk.X,pady=(0,4))
        ttk.Button(tools,text='−',width=3,command=lambda:self._zoom_pianta(1/1.25)).pack(side=tk.LEFT)
        ttk.Button(tools,text='+',width=3,command=lambda:self._zoom_pianta(1.25)).pack(side=tk.LEFT,padx=3)
        ttk.Button(tools,text='Adatta',command=self._reset_pianta).pack(side=tk.LEFT)
        self.zoom_var=tk.StringVar(value='100%');ttk.Label(tools,textvariable=self.zoom_var,width=7).pack(side=tk.LEFT,padx=6)
        ttk.Label(tools,text='Rotellina: zoom · Trascina: sposta').pack(side=tk.LEFT,padx=4)
        self.canvas_pianta = tk.Canvas(box_p, height=int(300 * self.scala), background="white",
                                       highlightthickness=1, highlightbackground="#c7ccd4")
        self.canvas_pianta.pack(fill=tk.BOTH, expand=True)
        self.canvas_pianta.bind("<Configure>", self._on_resize_pianta)

        box_s = ttk.Labelframe(tab, text="Sezione", padding=(8, 6))
        box_s.pack(fill=tk.BOTH, expand=True)
        self.canvas_sezione = tk.Canvas(box_s, height=int(220 * self.scala), background="white",
                                        highlightthickness=1, highlightbackground="#c7ccd4")
        self.canvas_sezione.pack(fill=tk.BOTH, expand=True)
        self.canvas_sezione.bind("<Configure>", self._on_resize_sezione)

    @staticmethod
    def _wrap_dinamico(label, contenitore, margine=30):
        """Adegua l'a-capo di un'etichetta alla larghezza disponibile del contenitore."""
        contenitore.bind("<Configure>",
                         lambda e: label.configure(wraplength=max(200, e.width - margine)), add="+")

    def _build_tab_derivate(self):
        tab = ScrollFrame(self.notebook)
        self.notebook.add(tab, text="GRANDEZZE DERIVATE")
        p = tab.inner
        self.val_base = {}
        self._tabella_valori(p, "Grandezze di calcolo derivate dai dati di input",
                             campi.GRANDEZZE_DI_BASE, self.val_base)

    def _build_tab_senza_armatura(self):
        tab = ScrollFrame(self.notebook)
        self.notebook.add(tab, text="SENZA ARMATURA")
        p = tab.inner
        tit = ttk.Label(p, text="Verifica a punzonamento senza armatura specifica",
                        style="Section.TLabel")
        tit.pack(anchor="w", pady=(4, 0))
        # barre di sfruttamento (stile mensole tozze) in cima alla scheda
        self.esito_senza = barre_esito(p, "Sfruttamento — EC2:2024 §8.4.3", after=tit, pady=(6, 4))
        self.val_senza = {}
        self._tabella_valori(p, "Risultati", campi.SENZA_ARMATURA, self.val_senza)
        self.lbl_esito_senza = ttk.Label(p, text="—", style="Big.TLabel", justify="left")
        self.lbl_esito_senza.pack(anchor="w", pady=(0, 12))
        self._wrap_dinamico(self.lbl_esito_senza, tab, 40)

    def _build_tab_con_armatura(self):
        tab = ScrollFrame(self.notebook)
        self.notebook.add(tab, text="CON ARMATURA")
        p = tab.inner
        tit = ttk.Label(p, text="Verifica a punzonamento con armatura specifica",
                        style="Section.TLabel")
        tit.pack(anchor="w", pady=(4, 0))
        self.esito_con = barre_esito(p, "Sfruttamento — EC2:2024 §8.4.4 e §8.4.5", after=tit, pady=(6, 4))
        self.val_con = {}
        self._tabella_valori(p, "Resistenza con armatura a punzonamento",
                             campi.CON_ARMATURA, self.val_con)
        self.val_dett = {}
        box = self._tabella_valori(p, "Perimetro esterno e dettagli costruttivi",
                                   campi.DETTAGLI_COSTRUTTIVI, self.val_dett)
        base = len(campi.DETTAGLI_COSTRUTTIVI)
        self.chk_lbl = {}
        for i, (key, testo) in enumerate((("chk_s0", "Prima fila (s0,min ≤ s0 ≤ s0,max)"),
                                          ("chk_sr", "Passo radiale (sr ≤ sr,max)"),
                                          ("chk_st", "Passo tangenziale (st ≤ st,max)"),
                                          ("chk_aout", "Ultima fila (0 ≤ aout ≤ aout,max)"),
                                          ("chk_phiw", "Diametro (ϕw ≤ ϕw,max)"))):
            st='RowEven.TLabel' if (base+i)%2==0 else 'RowOdd.TLabel'
            ttk.Label(box, text=testo,style=st).grid(row=base + i, column=0, sticky="nsew", pady=(0,1))
            lbl = ttk.Label(box, text="—", style=st, anchor="e")
            lbl.grid(row=base + i, column=1, columnspan=2, sticky="nsew",pady=(0,1))
            self.chk_lbl[key] = lbl
        ttk.Label(p, text="ESITO COMPLESSIVO", style="Section.TLabel").pack(anchor="w", pady=(2, 0))
        self.lbl_esito_tot = ttk.Label(p, text="—", style="Big.TLabel", justify="left")
        self.lbl_esito_tot.pack(anchor="w", pady=(0, 12))
        self._wrap_dinamico(self.lbl_esito_tot, tab, 40)

    # ---------------------------------------------------------------- calcolo
    def _carica_valori(self, valori):
        for key, var in self.input_vars.items():
            if key in valori:
                var.set(fmt_input(valori[key]))
        self._aggiorna_visibilita()
        self._recalculate(silenzioso=True)

    def _ripristina_iniziali(self):
        if not messagebox.askyesno(
                campi.APP_NAME,
                "Ripristinare i valori iniziali di tutti i dati di input?",
                parent=self):
            return
        self._carica_valori(DEFAULT_INPUTS)
        self.status_var.set("Valori iniziali ripristinati")

    def _read_inputs(self):
        values, errori = {}, []
        for key, var in self.input_vars.items():
            _lab, _un, tipo, _op = campi.INPUT_META[key]
            if tipo == "scelta":
                values[key] = var.get()
                continue
            try:
                shape = self.input_vars['tipo_sez'].get()
                if shape=='Circolare' and key in ('cx','cy'):
                    values[key] = parse_number(self.input_vars['Dc'].get())
                elif shape=='Quadrato' and key=='cy':
                    values[key] = parse_number(self.input_vars['cx'].get())
                elif shape!='Circolare' and key=='Dc':
                    values[key] = 0.0
                else:values[key] = parse_number(var.get())
            except ValueError:
                # campi nascosti (non pertinenti) vuoti o non numerici: valore neutro
                if key in campi.CONDIZIONI_VISIBILITA and \
                        self.input_vars[campi.CONDIZIONI_VISIBILITA[key][0]].get() \
                        not in campi.CONDIZIONI_VISIBILITA[key][1]:
                    values[key] = 0.0
                    continue
                etichetta = campi.INPUT_LABELS.get(key, (key, ""))[0]
                errori.append(etichetta.split("—")[0].strip() or key)
        if errori:
            raise InputError("Valori non numerici nei campi: " + ", ".join(errori))
        return values

    def _recalculate(self, silenzioso=False):
        try:
            inputs = self._read_inputs()
            res = calculate(inputs)
        except InputError as exc:
            self._azzera_risultati(str(exc))
            self.status_var.set(f"Errore di input: {exc}")
            self.status_lbl.configure(foreground=COL_NO)
            if not silenzioso:
                messagebox.showerror("Errore nei dati di input", str(exc))
            return
        except Exception as exc:                       # difesa generale GUI
            self._azzera_risultati("Errore imprevisto durante il calcolo")
            self.status_var.set("Errore imprevisto durante il calcolo")
            self.status_lbl.configure(foreground=COL_NO)
            if not silenzioso:
                messagebox.showerror("Errore", f"{exc}\n\n{traceback.format_exc()}")
            return

        self.status_lbl.configure(foreground="black")
        self._last_inputs = inputs
        self._last_result = res
        self._update_senza(res)
        self._update_con(res)
        self._update_schema(res)
        self._update_esito(res)
        self.status_var.set("Calcolo aggiornato — " + datetime.now().strftime("%H:%M:%S"))

    def _azzera_risultati(self, messaggio):
        """Dati non validi: cancella i risultati per non lasciare valori obsoleti."""
        self._last_result = None
        for store in (self.val_base, self.val_senza, self.val_con, self.val_dett):
            for lbl, _dec in store.values():
                lbl.configure(text="—")
        for lbl in self.chk_lbl.values():
            lbl.configure(text="—", foreground="black")
        for lbl in (self.lbl_esito_senza, self.lbl_esito_tot):
            lbl.configure(text="DATI NON VALIDI — " + messaggio, style="NonOK.TLabel")
        self.lbl_schema_info.configure(text="Dati non validi — " + messaggio, foreground=COL_NO)
        self.esito_senza.svuota("DATI NON VALIDI")
        self.esito_con.svuota("DATI NON VALIDI")
        self.canvas_pianta.delete("all")
        self.canvas_sezione.delete("all")

    @staticmethod
    def _stile_esito(testo):
        if testo.startswith("VERIFICA SODDISFATTA"):
            return "OK.TLabel"
        return "NonOK.TLabel"

    def _riempi(self, store, res):
        for key, (lbl, dec) in store.items():
            lbl.configure(text=fmt(res.get(key), dec))

    def _update_senza(self, res):
        self._riempi(self.val_base, res)
        self._riempi(self.val_senza, res)
        txt = res["esito_senza"]
        if txt.startswith("VERIFICA SODDISFATTA"):
            self.lbl_esito_senza.configure(
                text="VERIFICA SODDISFATTA — OK (τEd ≤ τRd,c: armatura non richiesta)",
                style="OK.TLabel")
        else:
            self.lbl_esito_senza.configure(
                text="ARMATURA A PUNZONAMENTO NECESSARIA (τEd > τRd,c)",
                style="NonOK.TLabel")

    def _update_con(self, res):
        self._riempi(self.val_con, res)
        self._riempi(self.val_dett, res)
        for key, lbl in self.chk_lbl.items():
            testo = res[key]
            col = COL_OK if testo == "VERIFICA SODDISFATTA" else (
                COL_NA if testo.startswith("NON APPLICABILE") or testo.startswith("NON DEFINITA")
                else COL_NO)
            lbl.configure(text=testo, foreground=col)
        self.lbl_esito_tot.configure(text=res["esito_tot"],
                                     style=self._stile_esito(res["esito_tot"]))

    def _update_esito(self, res):
        """Barre di sfruttamento nelle schede SENZA ARMATURA e CON ARMATURA (stile mensole tozze)."""
        serve = res["serve_armatura"]
        self.esito_senza.mostra([riga("Senza armatura τEd ≤ max(τRd,c; τRd,c,min)", res["tauEd"],
                                      max(res["tauRdc"], res["tauRdcmin"]), "MPa", dec=3, eta=res["URc"],
                                      ok=None if serve else True,
                                      stato="ARMATURA NECESSARIA" if serve else "OK")])
        righe = []
        if serve:
            righe += [riga("Con armatura τEd ≤ τRd,cs", res["tauEd"], res["tauRdcs"], "MPa", dec=3, eta=res["URcs"]),
                      riga("Limite τEd ≤ τRd,max", res["tauEd"], res["tauRdmax"], "MPa", dec=3, eta=res["URmax"])]
            for key, testo in (("chk_s0", "Prima fila s0"), ("chk_sr", "Passo radiale sr"),
                               ("chk_st", "Passo tangenziale st"), ("chk_aout", "Ultima fila aout"),
                               ("chk_phiw", "Diametro ϕw")):
                t = res[key]
                ok = True if t == "VERIFICA SODDISFATTA" else None if t.startswith(("NON APPLICABILE", "NON DEFINITA")) else False
                righe.append(riga(testo, None, None, "—", ok=ok, stato="OK" if ok else t))
        else:
            righe.append(riga("Armatura a punzonamento", None, None, "—", stato="NON RICHIESTA"))
        self.esito_con.mostra(righe)

    # ---------------------------------------------------------------- SCHEMA
    def _update_schema(self, res):
        parti = [f"{res['tipo_elemento']} — supporto {res['pos_supp'].lower()}"]
        hx, hy, circ = schema.semi_dimensioni_supporto(res)
        parti.append(f"colonna circolare Ø{fmt_auto(res['Dc'])} mm" if circ
                     else f"colonna {fmt_auto(res['cx'])}×{fmt_auto(res['cy'])} mm")
        parti.append(f"b0 = {fmt(res['b0'], 0)} mm · b0,5 = {fmt(res['b05'], 0)} mm")
        if res["b05out"] is not None:
            parti.append(f"b0,5,out = {fmt(res['b05out'], 0)} mm")
        info = "   |   ".join(parti)
        note = []
        if not res["serve_armatura"]:
            note.append("armatura a punzonamento non richiesta (URc ≤ 1): "
                        "sono mostrate le file impostate in input")
        if res["pos_supp"] != "Interno":
            note.append("schema a filo dei bordi liberi, senza sbalzi; perimetri di calcolo manuali")
        if note:
            testo_note = "; ".join(note)
            info += "\n" + testo_note[0].upper() + testo_note[1:] + "."
        self.lbl_schema_info.configure(text=info, foreground="#5a6675")
        self._disegna_pianta(res)
        self._disegna_sezione(res)

    def _font_ui(self,size):
        return self.monitor_adapter.font_for(('Segoe UI',size)) if hasattr(self,'monitor_adapter') else ('Segoe UI',size)

    def _zoom_pianta(self,factor,x=None,y=None):
        old=self._plan_zoom;new=max(.5,min(6.,old*factor));factor=new/old
        cx,cy=self.canvas_pianta.winfo_width()/2,self.canvas_pianta.winfo_height()/2
        x=cx if x is None else x;y=cy if y is None else y
        px,py=self._plan_pan;self._plan_pan=((x-cx)*(1-factor)+px*factor,(y-cy)*(1-factor)+py*factor)
        self._plan_zoom=new;self.zoom_var.set(f'{new*100:.0f}%');self._disegna_pianta(self._last_result);return 'break'

    def _reset_pianta(self):
        self._plan_zoom=1.;self._plan_pan=(0.,0.);self.zoom_var.set('100%');self._disegna_pianta(self._last_result);return 'break'

    def _pan_begin(self,event):
        self._pan_start=(event.x,event.y,self._plan_pan);self.canvas_pianta.configure(cursor='fleur');return 'break'

    def _pan_move(self,event):
        if self._pan_start:
            x,y,(px,py)=self._pan_start;self._plan_pan=(px+event.x-x,py+event.y-y);self._disegna_pianta(self._last_result)
        return 'break'

    def _on_resize_pianta(self, event):
        self._disegna_pianta(self._last_result, event=event)

    def _on_resize_sezione(self, event):
        self._disegna_sezione(self._last_result, event=event)

    @staticmethod
    def _dim(canvas, event):
        w = event.width if event is not None else canvas.winfo_width()
        h = event.height if event is not None else canvas.winfo_height()
        return w, h

    @staticmethod
    def _etichetta(cv, x, y, testo, anchor, colore, font):
        """Testo con sfondo bianco: resta leggibile anche se una linea lo attraversa."""
        t = cv.create_text(x, y, text=testo, anchor=anchor, font=font, fill=colore)
        bb = cv.bbox(t)
        if bb:
            r = cv.create_rectangle(bb[0] - 2, bb[1], bb[2] + 2, bb[3], fill="white", outline="")
            cv.tag_lower(r, t)
        return t

    def _disegna_pianta(self, res, event=None):
        cv = self.canvas_pianta
        w, h = self._dim(cv, event)
        cv.delete("all")
        if res is None or w < 60 or h < 60:
            return
        if getattr(self,'_plan_geometry_result',None) is not res:
            self._plan_geometry=schema.geometria_pianta(res);self._plan_geometry_result=res
        g = self._plan_geometry
        ex, ey = g["estensione"]
        xmin,ymin,xmax,ymax=g["limiti"]
        ex=(xmax-xmin)/2;ey=(ymax-ymin)/2
        cx0=(xmin+xmax)/2;cy0=(ymin+ymax)/2
        font_t = self._font_ui(9)
        font_s = self._font_ui(8)
        m = 42 * self.scala
        alto = 42 * self.scala        # spazio per titolo
        basso = 48 * self.scala       # spazio per legenda
        s = min((w - 2 * m) / (2 * ex), (h - alto - basso - m) / (2 * ey))
        if s <= 0:
            return
        x0, y0 = w / 2.0, alto + (h - alto - basso) / 2.0

        def P(pt):
            return x0 + (pt[0]-cx0) * s, y0 - (pt[1]-cy0) * s

        def flat(poly):
            return [c for p in poly for c in P(p)]

        def contorno(poly,color,width=1,dash=()):
            for a,b in schema.segmenti_interni(poly,res):cv.create_line(*P(a),*P(b),fill=color,width=width,dash=dash)

        # riquadro di soletta / platea
        cv.create_rectangle(x0 - ex * s, y0 - ey * s, x0 + ex * s, y0 + ey * s,
                            fill=COL_SOLETTA, outline="#333333", width=2)
        # assi di simmetria
        cv.create_line(*P((xmin,0)),*P((xmax,0)), fill="#9aa5b1", dash=(6, 3, 1, 3))
        cv.create_line(*P((0,ymin)),*P((0,ymax)), fill="#9aa5b1", dash=(6, 3, 1, 3))

        # anelli guida delle file e barre/pioli
        for f in g["file"]:
            contorno(f["anello"],"#a9b4c1",dash=(2,3))
        r = max(2.6 * self.scala, 0.0)
        for f in g["file"]:
            for pt in f["punti"]:
                px, py = P(pt)
                if res['tipo_w']=='Pioli':
                    cv.create_oval(px-r,py-r,px+r,py+r,fill=COL_STUD,outline=COL_HEADER,width=1,tags='piolo')
                elif res['tipo_w']=='Staffe chiuse':
                    cv.create_rectangle(px-1.7*r,py-r,px+1.7*r,py+r,outline=COL_STUD,width=2,tags='staffa')
                else:
                    cv.create_line(px-r,py-r,px+r,py+r,px+2*r,py,fill=COL_STUD,width=2,tags='spillo')

        # perimetri di controllo (forma EC2: angoli arrotondati)
        contorno(g["perimetro_b05"],COL_ACCENT,2,(6,3))
        ytop = max(p[1] for p in g["perimetro_b05"])
        self._etichetta(cv, x0 - 4, P((0,ytop))[1]-2, "b0,5", "se", COL_ACCENT, font_s)
        if g["perimetro_out"] is not None:
            contorno(g["perimetro_out"],COL_NO,2,(6,3))
            ytop2 = max(p[1] for p in g["perimetro_out"])
            self._etichetta(cv, x0 + 4, P((0,ytop2))[1]-2, "b0,5,out", "sw", COL_NO, font_s)

        # supporto
        cv.create_polygon(flat(g["supporto"]), fill=COL_COLONNA, outline=COL_HEADER, width=2)

        hx,hy,circular=g['semi_supporto']
        # Dimension lines in screen coordinates, one spacing dimension per direction.
        left,top=P((-hx,hy));right,bottom=P((hx,-hy))
        support_y=y0-ey*s-14*self.scala
        support_x=x0-ex*s-14*self.scala
        for xx in (left,right):cv.create_line(xx,top,xx,support_y-4,fill='#9aa5b1')
        self._quota(cv,(left,support_y),(right,support_y),
                    f"Øc = {fmt_auto(res['Dc'])} mm" if circular else f"cx = {fmt_auto(res['cx'])} mm",font_s)
        if not circular:
            for yy in (top,bottom):cv.create_line(left,yy,support_x-4,yy,fill='#9aa5b1')
            self._quota(cv,(support_x,top),(support_x,bottom),f"cy = {fmt_auto(res['cy'])} mm",font_s)
        if len(g['file'])>=2:
            sx,sy=schema.passo_file(res)
            a0=g['file'][0]['offset'];a1=g['file'][1]['offset']
            ax0,ay0=a0 if isinstance(a0,tuple) else (a0,a0)
            ax1,ay1=a1 if isinstance(a1,tuple) else (a1,a1)
            ydim=y0+ey*s+9*self.scala;xdim=x0+ex*s+9*self.scala
            self._quota(cv,(P((hx+ax0,0))[0],ydim),(P((hx+ax1,0))[0],ydim),f"{'sr' if res['disp_w']=='Radiale' else 'sxw'} = {fmt_auto(sx)} mm",font_s)
            self._quota(cv,(xdim,P((0,hy+ay0))[1]),(xdim,P((0,hy+ay1))[1]),f"{'sr' if res['disp_w']=='Radiale' else 'syw'} = {fmt_auto(sy)} mm",font_s)

        if res['pos_supp']!='Interno':
            cv.create_line(*P((xmin,ymin)),*P((xmin,ymax)),fill=COL_NO,width=3,tags='bordo_libero')
            if res['pos_supp']=='Angolo':cv.create_line(*P((xmin,ymin)),*P((xmax,ymin)),fill=COL_NO,width=3,tags='bordo_libero')
        # Zoom acts on geometry and dimensions; title/legend remain fixed and readable.
        for item in cv.find_all():cv.addtag_withtag('plan_geom',item)
        cv.scale('plan_geom',w/2,h/2,self._plan_zoom,self._plan_zoom)
        cv.move('plan_geom',*self._plan_pan)
        cv.create_text(w / 2.0, 4 * self.scala, anchor="n", font=font_t, fill=COL_HEADER,
                       text=(f"{res['tipo_elemento']} · {res['pos_supp']} · {res['tipo_w']} · {res['disp_w'].lower()}, "
                             f"{fmt_auto(res['nper'])} perimetri, s0 = {fmt_auto(res['s0'])} mm"
                             if g["valide"] else
                             "Armatura a punzonamento non definita (passi o numero di perimetri nulli)"))
        if res['pos_supp']!='Interno':
            cv.create_text(w/2,22*self.scala,anchor='n',font=font_s,fill=COL_ACCENT,
                           text='Supporto a filo dei bordi liberi · perimetri di calcolo manuali')
        self._legenda(cv, w, h, font_s, [
            ("riq", COL_COLONNA, COL_HEADER, "Supporto"),
            ("lin", COL_ACCENT, None, "Perimetro b0,5"),
            ("lin", COL_NO, None, "Perimetro b0,5,out"),
            ("pt", COL_STUD, COL_HEADER, "Armatura"),
        ])

    def _disegna_sezione(self, res, event=None):
        cv = self.canvas_sezione
        w, h = self._dim(cv, event)
        cv.delete("all")
        if res is None or w < 60 or h < 60:
            return
        g = schema.geometria_sezione(res)
        xs0, ys0, xs1, ys1 = g["soletta"]
        px0, py0, px1, py1 = g["pilastro"]
        font_t = self._font_ui(9)
        font_s = self._font_ui(8)
        m = 62 * self.scala
        alto = 42 * self.scala
        basso = 26 * self.scala
        ext_x = xs1 - xs0
        ymin=min(py0,ys0);ymax=max(py1,ys1)
        ext_y = ymax - ymin
        s = min((w - 2 * m) / ext_x, (h - alto - basso) / ext_y)
        if s <= 0:
            return
        ox = w / 2.0-(xs0+xs1)/2*s
        oy = h - basso + ymin*s          # includes the column below a slab

        def X(x):
            return ox + x * s

        def Y(y):
            return oy - y * s

        # pilastro (sopra) e soletta
        cv.create_rectangle(X(px0), Y(py1), X(px1), Y(py0), fill=COL_COLONNA,
                            outline=COL_HEADER, width=2)
        cv.create_rectangle(X(xs0), Y(ys1), X(xs1), Y(ys0), fill=COL_SOLETTA,
                            outline="#333333", width=2)
        # il pilastro attraversa visivamente il solo bordo superiore della soletta
        cv.create_line(X(px0) + 1, Y(ys1 if res["tipo_elemento"]=="Platea" else ys0), X(px1) - 1, Y(ys1 if res["tipo_elemento"]=="Platea" else ys0), fill=COL_COLONNA, width=2)

        # contorni di controllo
        for xv, colore, nome in ((g["x_b05"], COL_ACCENT, "b0,5"), (g["x_out"], COL_NO, "b0,5,out")):
            if xv is None:
                continue
            for segno in ((1,-1) if res["pos_supp"]=="Interno" else (1,)):
                cv.create_line(X(segno * xv), Y(ys0) + 4, X(segno * xv), Y(ys1) - 8 * self.scala,
                               fill=colore, dash=(5, 3), width=2)
            dy = 10 * self.scala if nome == "b0,5" else 24 * self.scala
            self._etichetta(cv, X(xv), Y(ys1) - dy, nome, "s", colore, font_s)

        # Symbolic reinforcement: headed studs, closed links, single hooked legs.
        for xb,yb0,yb1 in g['barre']:
            xx,ya,yb=X(xb),Y(yb0),Y(yb1);q=4*self.scala
            if res['tipo_w']=='Staffe chiuse':
                cv.create_rectangle(xx-q,ya,xx+q,yb,outline=COL_STUD,width=2,tags='staffa')
                cv.create_line(xx-q,ya,xx+q*.5,ya+q,fill=COL_STUD,width=2,tags='staffa')
            elif res['tipo_w']=='Spilli singoli':
                cv.create_line(xx+q,ya-q,xx,ya,xx,yb,xx-q,yb+q,fill=COL_STUD,width=2,tags='spillo')
            else:
                cv.create_line(xx,ya,xx,yb,fill=COL_STUD,width=2,tags='piolo')
                for yy in (ya,yb):cv.create_line(xx-q,yy,xx+q,yy,fill=COL_STUD,width=2,tags='piolo')

        # quote: spessore h (a sinistra) e altezza resistente dv (a destra)
        xq = X(xs0) - 10 * self.scala
        cv.create_line(xq, Y(ys0), xq, Y(ys1), arrow=tk.BOTH, fill=COL_HEADER)
        cv.create_text(xq - 4, (Y(ys0) + Y(ys1)) / 2.0, text=f"h = {fmt_auto(res['h'])}", angle=90,
                       font=font_s, fill=COL_HEADER, anchor="s")
        xr = X(xs1) + 10 * self.scala
        dv = min(res["dv"], res["h"])
        dv_start=ys1 if res['tipo_elemento']=='Platea' else ys0
        dv_end=dv_start-dv if res['tipo_elemento']=='Platea' else dv_start+dv
        cv.create_line(xr, Y(dv_start), xr, Y(dv_end), arrow=tk.BOTH, fill=COL_HEADER)
        cv.create_text(xr + 4, (Y(dv_start) + Y(dv_end)) / 2.0, text=f"dv = {fmt_auto(res['dv'])}",
                       angle=270, font=font_s, fill=COL_HEADER, anchor="s")
        xr_out=X(xs1)+36*self.scala
        depth=min(res['dv_out'],res['h'])
        start=ys1 if res['tipo_elemento']=='Platea' else ys0
        end=start-depth if res['tipo_elemento']=='Platea' else start+depth
        self._quota(cv,(xr_out,Y(start)),(xr_out,Y(end)),f"dv,out = {fmt_auto(res['dv_out'])} mm",font_s)
        hx = g["semi_supporto"][0]
        cv.create_text(X(0), Y(py1) - 3, anchor="s", font=font_s, fill=COL_HEADER,
                       text=(f"Ø{fmt_auto(res['Dc'])}" if g["semi_supporto"][2]
                             else f"cx = {fmt_auto(res['cx'])}"))
        cv.create_text(w / 2.0, h - 6, anchor="s", font=font_t, fill=COL_HEADER,
                       text=("Sezione secondo l'asse x — armatura a punzonamento: "
                             f"{res['tipo_w'].lower()}, altezza dv,out = {fmt_auto(res['dv_out'])} mm"
                             if g["valide"] else "Sezione secondo l'asse x (armatura a punzonamento non definita)"))

    def _quota(self,cv,start,end,text,font):
        x1,y1=start;x2,y2=end
        cv.create_line(x1,y1,x2,y2,arrow=tk.BOTH,fill=COL_HEADER,tags='quota')
        vertical=abs(y2-y1)>abs(x2-x1)
        if vertical:
            for yy in (y1,y2):cv.create_line(x1-4,yy,x1+4,yy,fill=COL_HEADER)
            cv.create_text(x1+5,(y1+y2)/2,text=text,angle=270,anchor='s',font=font,fill=COL_HEADER,tags='quota')
        else:
            for xx in (x1,x2):cv.create_line(xx,y1-4,xx,y1+4,fill=COL_HEADER)
            self._etichetta(cv,(x1+x2)/2,y1-5,text,'s',COL_HEADER,font)

    def _legenda(self, cv, w, h, font, voci):
        x = 12 * self.scala
        y = h - 12 * self.scala
        for tipo, c1, c2, testo in voci:
            if tipo == "riq":
                cv.create_rectangle(x, y - 5, x + 14, y + 5, fill=c1, outline=c2, width=2)
                x += 20
            elif tipo == "lin":
                cv.create_line(x, y, x + 18, y, fill=c1, width=2, dash=(5, 3))
                x += 24
            else:
                r = 3.5
                cv.create_oval(x + 4, y - r, x + 4 + 2 * r, y + r, fill=c1, outline=c2)
                x += 20
            t = cv.create_text(x, y, text=testo, anchor="w", font=font)
            bb = cv.bbox(t)
            x = (bb[2] if bb else x + 100) + 18 * self.scala

    # ------------------------------------------------------------ progetto
    def _set_dirty(self, *_a):
        self._dirty = True
        self.title(self._titolo_finestra())

    def _titolo_finestra(self):
        nome = os.path.basename(self._file_corrente) if self._file_corrente else "senza nome"
        segno = " •" if getattr(self, "_dirty", False) else ""
        return f"{campi.APP_NAME} — {campi.AUTORE} — [{nome}{segno}]"

    def _salva_progetto(self):
        if not self._file_corrente:
            return self._salva_progetto_come()
        return self._scrivi_progetto(self._file_corrente)

    def _salva_progetto_come(self):
        path = filedialog.asksaveasfilename(
            title="Salva i dati inseriti",
            defaultextension=campi.ESTENSIONE_PROGETTO,
            initialfile="verifica_punzonamento" + campi.ESTENSIONE_PROGETTO,
            filetypes=[("Dati verifica punzonamento", "*" + campi.ESTENSIONE_PROGETTO),
                       ("Tutti i file", "*.*")])
        if not path:
            return None
        return self._scrivi_progetto(path)

    def _scrivi_progetto(self, path):
        dati = {
            "applicazione": campi.APP_NAME,
            "autore": campi.AUTORE,
            "versione": campi.VERSIONE,
            "data": datetime.now().isoformat(timespec="seconds"),
            "input": {k: v.get() for k, v in self.input_vars.items()},
        }
        try:
            with open(path, "w", encoding="utf-8") as f:
                json.dump(dati, f, ensure_ascii=False, indent=2)
        except OSError as exc:
            messagebox.showerror("Errore di salvataggio", str(exc))
            return None
        self._file_corrente = path
        self._dirty = False
        self.title(self._titolo_finestra())
        self.status_var.set(f"Dati salvati in {path}")
        return path

    def _apri_progetto(self):
        if self._dirty and not messagebox.askyesno(
                "Dati non salvati",
                "I dati correnti non sono stati salvati. Continuare comunque?"):
            return
        path = filedialog.askopenfilename(
            title="Apri dati salvati",
            filetypes=[("Dati verifica punzonamento", "*" + campi.ESTENSIONE_PROGETTO),
                       ("Tutti i file", "*.*")])
        if not path:
            return
        try:
            with open(path, "r", encoding="utf-8") as f:
                dati = json.load(f)
        except (OSError, ValueError) as exc:
            messagebox.showerror("Errore di apertura", str(exc))
            return
        ingressi = dati.get("input", {})
        mancanti = [k for k in self.input_vars if k not in ingressi]
        for key, var in self.input_vars.items():
            if key in ingressi:
                var.set(str(ingressi[key]))
        self._aggiorna_visibilita()
        self._file_corrente = path
        self._dirty = False
        self.title(self._titolo_finestra())
        self._recalculate(silenzioso=True)
        msg = f"Dati caricati da {path}"
        if mancanti:
            msg += f" (campi non presenti nel file: {', '.join(mancanti)})"
        self.status_var.set(msg)

    def _on_close(self):
        if self._dirty and not messagebox.askyesno(
                "Uscita", "I dati non sono stati salvati. Uscire comunque?"):
            return
        self.destroy()

    # -------------------------------------------------------- esportazioni
    def _export_csv(self):
        if not self._last_result:
            messagebox.showwarning("Esportazione", "Nessun risultato valido da esportare.")
            return
        path = filedialog.asksaveasfilename(
            defaultextension=".csv", filetypes=[("File CSV", "*.csv")],
            title="Esporta risultati in CSV", initialfile="risultati_punzonamento.csv")
        if not path:
            return
        res = self._last_result
        try:
            with open(path, "w", newline="", encoding="utf-8-sig") as f:
                w = csv.writer(f, delimiter=";")
                w.writerow([campi.APP_NAME, campi.AUTORE])
                w.writerow(["Data", datetime.now().strftime("%d/%m/%Y %H:%M")])
                w.writerow([])
                w.writerow(["Dato di input", "Valore", "Unita"])
                for _sez, lista in campi.INPUT_SECTIONS:
                    for key, label, unit, _tp, _op in lista:
                        w.writerow([label, fmt_auto(self._last_inputs.get(key)), unit])
                for titolo, lista in (("Grandezze di calcolo", campi.GRANDEZZE_DI_BASE),
                                      ("Verifica senza armatura", campi.SENZA_ARMATURA),
                                      ("Verifica con armatura", campi.CON_ARMATURA),
                                      ("Dettagli costruttivi", campi.DETTAGLI_COSTRUTTIVI)):
                    w.writerow([])
                    w.writerow([titolo, "Valore", "Unita"])
                    for key, label, unit, dec, _nota in lista:
                        w.writerow([label, fmt(res.get(key), dec), unit])
                w.writerow([])
                w.writerow(["Esito senza armatura", res["esito_senza"]])
                for key, testo in (("chk_s0", "Verifica distanza prima fila"),
                                   ("chk_sr", "Verifica passo radiale"),
                                   ("chk_phiw", "Verifica diametro armatura"),
                                   ("chk_st", "Verifica passo tangenziale"),
                                   ("chk_aout", "Verifica posizione ultima fila")):
                    w.writerow([testo, res[key]])
                w.writerow(["ESITO COMPLESSIVO", res["esito_tot"]])
            self.status_var.set(f"Risultati esportati in {path}")
        except OSError as exc:
            messagebox.showerror("Errore esportazione", str(exc))

    def _export_word(self):
        if not self._last_result:
            messagebox.showwarning("Esportazione", "Nessun risultato valido da esportare.")
            return
        path = filedialog.asksaveasfilename(
            defaultextension=".docx",
            filetypes=[("Documento Word", "*.docx")],
            title="Esporta relazione di calcolo",
            initialfile="Relazione_verifica_punzonamento.docx")
        if not path:
            return
        try:
            from relazione import esporta_relazione
            esporta_relazione(path, self._last_inputs, self._last_result)
        except Exception as exc:
            messagebox.showerror("Errore esportazione Word",
                                 f"{exc}\n\n{traceback.format_exc()}")
            return
        self.status_var.set(f"Relazione di calcolo salvata in {path}")
        if messagebox.askyesno("Relazione creata",
                               "Relazione di calcolo creata correttamente.\n\n"
                               "Aprire il documento adesso?"):
            self._apri_file(path)

    @staticmethod
    def _apri_file(path):
        try:
            if sys.platform == "win32":
                os.startfile(path)                     # noqa: S606
            elif sys.platform == "darwin":
                os.system(f'open "{path}"')
            else:
                os.system(f'xdg-open "{path}"')
        except Exception:
            pass

    def _info(self):
        messagebox.showinfo(
            "Informazioni",
            f"{campi.APP_NAME}\nVersione {campi.VERSIONE}\n\n{campi.AUTORE}\n\n"
            "Verifica a punzonamento di solette e platee in cemento armato secondo "
            "UNI EN 1992-1-1:2024 §8.4: senza armatura specifica e con armatura "
            "(pioli, staffe chiuse, spilli), con schema in pianta e in sezione.\n\n"
            "Applicazione autonoma: nessuna installazione o libreria esterna "
            "richiesta. I dati inseriti possono essere salvati in file "
            f"{campi.ESTENSIONE_PROGETTO} e riaperti in seguito.")


def main():
    abilita_alta_risoluzione()
    app = PunzonamentoApp()
    if "--smoke-test" in sys.argv:
        assert app._last_result is not None
        app.after(700,app.destroy)
    app.mainloop()


if __name__=='__main__' and '--verify-standard' in sys.argv:
    from verifica_standard import check
    check(sys.argv[sys.argv.index('--verify-standard')+1])
    sys.exit(0)
if __name__ == "__main__":
    main()
