# -*- coding: utf-8 -*-
"""
gui_app.py
Applicazione desktop standalone (Tkinter, solo libreria standard) per la
verifica a taglio di sezioni in c.a. con confronto fra 13 formulazioni
normative.

Funzioni principali
  • interfaccia ad alta risoluzione (DPI aware su Windows)
  • immagini delle formule di norma in ogni scheda
  • salvataggio e riapertura dei dati inseriti in file .vtca (nessuna
    installazione richiesta: è un semplice file di testo JSON)
  • esportazione dei risultati in CSV
  • esportazione della relazione di calcolo in Microsoft Word (.docx)

Avvio:  python gui_app.py
Build:  pyinstaller VerificaTaglioCA.spec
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
from campi import fmt, fmt_auto, fmt_input, parse_number
from calc_engine import calculate, DEFAULT_INPUTS, InputError, punti_sezione, curva_taglio_cottheta
from pannello_esito import barre_esito, riga

COL_BG = "#f4f6f9"
COL_HEADER = "#10233a"
COL_ACCENT = "#1a4d7a"
COL_OK = "#0a7a2a"
COL_NO = "#b30000"
COL_NA = "#6f7782"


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


class ShearCheckApp(tk.Tk):
    def __init__(self):
        super().__init__()
        self.input_vars = {}
        self.meta_vars = {}
        self._formula_widgets=[]
        self.input_rows={}
        self._images = {}                 # riferimenti alle PhotoImage (necessari)
        self._last_result = None
        self._file_corrente = None
        self._dirty = False

        self._setup_scaling()
        self._setup_icon()
        self.title(self._titolo_finestra())
        self.geometry("1320x860")
        self.minsize(1080, 700)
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
        from adattamento_monitor import AdattamentoTaglio
        self.monitor_adapter=AdattamentoTaglio(self)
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
        # posizione iniziale del divisorio: colonna di input completamente leggibile
        self.after(120, lambda: self._posiziona_divisorio(self.larghezza_input))
        self.after(600, lambda: self._posiziona_divisorio(self.larghezza_input))
        self.notebook = ttk.Notebook(right)
        self.notebook.pack(fill=tk.BOTH, expand=True)
        self._build_tab_derivate()
        self._build_tab_senza_armatura()
        self._build_tab_con_armatura()
        self._build_tab_confronto()

        self.status_var = tk.StringVar(value="Pronto")
        ttk.Label(self, textvariable=self.status_var, relief=tk.SUNKEN,
                  anchor="w", padding=(8, 4)).pack(side=tk.BOTTOM, fill=tk.X)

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
        ttk.Label(head, text="Verifica a taglio sezioni in c.a.",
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
            for key, label, unit in fields:
                ttk.Label(parent, text=label).grid(
                    row=r, column=0, sticky="w", padx=(6, 8), pady=0)
                var = tk.StringVar()
                entry = tk.Entry(parent, textvariable=var, width=11, justify="left",font=("Segoe UI",10),bd=0,highlightthickness=1,highlightbackground="#a6a6a6",highlightcolor="#a6a6a6",exportselection=False)
                entry.grid(row=r, column=1, sticky="e", padx=4, pady=0)
                entry.bind("<Return>", lambda e: self._recalculate())
                entry.bind("<FocusOut>", lambda e: self._recalculate())
                var.trace_add("write", lambda *_a: self._set_dirty())
                ttk.Label(parent, text=unit, width=5).grid(row=r, column=2, sticky="w")
                self.input_rows[key]=entry
                self.input_vars[key] = var
                r += 1
        parent.columnconfigure(0, weight=1)
        parent.columnconfigure(1, weight=0)

    # --------------------------------------------------------------- schede
    def _immagine_formula(self, parent, fid, pady=(2, 8)):
        """Inserisce l'immagine della formula (PNG generato da norme.py)."""
        scale = min((100,125,150,175,200,250,300),key=lambda value:abs(value-self.scala*100))
        path = campi.resource_path("assets", "formule", f"{fid}@{scale}dpi.png")
        if not os.path.isfile(path):
            path = campi.formula_image(fid, hidpi=self.hidpi)
        try:
            img = tk.PhotoImage(file=path)
        except tk.TclError:
            return None
        self._images[f"f_{fid}_{id(parent)}"] = img
        lbl = tk.Label(parent, image=img, background=COL_BG, borderwidth=0)
        lbl.pack(anchor="w", pady=pady, padx=2)
        self._formula_widgets.append((lbl,fid))
        return lbl

    def _build_tab_derivate(self):
        tab = ScrollFrame(self.notebook)
        self.notebook.add(tab, text="Grandezze derivate")
        p = tab.inner
        ttk.Label(p, text="Grandezze derivate dai dati di input",
                  style="Section.TLabel").pack(anchor="w", pady=(4, 2))


        box_sezione = ttk.Labelframe(p, text="Sezione trasversale (schema)", padding=(10, 8))
        box_sezione.pack(fill=tk.BOTH, expand=True, pady=(0, 10))
        self.canvas_sezione = tk.Canvas(box_sezione, height=int(260 * self.scala),
                                         background="white", highlightthickness=1,
                                         highlightbackground="#c7ccd4")
        self.canvas_sezione.pack(fill=tk.BOTH, expand=True)
        self.canvas_sezione.bind("<Configure>", self._on_resize_sezione)


        griglia = ttk.Labelframe(p, text="Valori calcolati", padding=(10, 8))
        griglia.pack(fill=tk.X, pady=(8, 10))
        self.derived_labels = {}
        ttk.Label(griglia, text="Parametro", style="Section.TLabel").grid(
            row=0, column=0, sticky="w")
        ttk.Label(griglia, text="Valore", style="Section.TLabel").grid(
            row=0, column=1, sticky="e", padx=(20, 0))
        ttk.Label(griglia, text="Unità", style="Section.TLabel").grid(
            row=0, column=2, sticky="w", padx=(12, 0))
        for i, (key, label, unit) in enumerate(campi.DERIVED_LABELS, start=1):
            ttk.Label(griglia, text=label).grid(row=i, column=0, sticky="w", pady=1)
            val = ttk.Label(griglia, text="-", style="Value.TLabel", anchor="e", width=16)
            val.grid(row=i, column=1, sticky="e", padx=(20, 0), pady=1)
            ttk.Label(griglia, text=unit).grid(row=i, column=2, sticky="w",
                                               padx=(12, 0), pady=1)
            self.derived_labels[key] = val


    def _build_tab_senza_armatura(self):
        tab = ScrollFrame(self.notebook)
        self.notebook.add(tab, text="Senza armatura trasversale")
        p = tab.inner
        f = norme.FORMULE_NTC[0]
        ttk.Label(p, text="Elementi senza armatura trasversale a taglio",
                  style="Section.TLabel").pack(anchor="w", pady=(4, 0))

        box = ttk.Labelframe(p, text="Risultati", padding=(10, 8))
        box.pack(fill=tk.X, pady=(4, 10))
        self.lbl_VRdc = self._kv_row(box, "VRd,c — resistenza a taglio [4.1.23]", "kN")
        self.lbl_VEdred1 = self._kv_row(box, "VEd,red — taglio di progetto ridotto", "kN")
        self.lbl_idx57 = self._kv_row(box, "Indice VEd,red / VRd,c", "-")
        self.lbl_esito59 = ttk.Label(p, text="-", style="Big.TLabel")
        self.lbl_esito59.pack(anchor="w", pady=(2, 12))

    def _build_tab_con_armatura(self):
        tab = ScrollFrame(self.notebook)
        self.notebook.add(tab, text="Con armatura trasversale")
        p = tab.inner
        titolo = ttk.Label(p, text="Elementi con armatura trasversale a taglio",
                           style="Section.TLabel")
        titolo.pack(anchor="w", pady=(4, 0))
        # barre di sfruttamento del percorso NTC (stile mensole tozze), in cima alla scheda
        self.esito = barre_esito(p, "Sfruttamento — NTC 2018 §4.1.2.3.5", after=titolo,
                                 pady=(6, 0))

        box = ttk.Labelframe(p, text="Risultati", padding=(10, 8))
        box.pack(fill=tk.X, pady=(8, 10))
        self.lbl_VRsd = self._kv_row(box, "VRsd — lato acciaio [4.1.27]", "kN")
        self.lbl_VRcd = self._kv_row(box, "VRcd — lato calcestruzzo [4.1.28]", "kN")
        self.lbl_theta_eq = self._kv_row(box, "θ per VRcd = VRsd (entro i limiti)", "°")
        self.lbl_VRd = self._kv_row(box, "VRd = min(VRsd; VRcd) [4.1.29]", "kN")
        self.lbl_idx65 = self._kv_row(box, "Indice VEd,red / VRd", "-")
        self.lbl_ctgok = self._kv_row(box, "ctgθ nei limiti di norma [4.1.25]", "")
        self.lbl_limite = self._kv_row(box, "Limite appoggio non ridotto [4.1.33]", "-")
        self.lbl_esito67 = ttk.Label(p, text="-", style="Big.TLabel")
        self.lbl_esito67.pack(anchor="w", pady=(2, 12))

        box_curva = ttk.Labelframe(
            p, text="Andamento VRsd, VRcd, VRd al variare di ctgθ (1 ≤ ctgθ ≤ 2,5)",
            padding=(10, 8))
        box_curva.pack(fill=tk.BOTH, expand=True, pady=(0, 10))
        self.canvas_taglio = tk.Canvas(box_curva, height=int(260 * self.scala),
                                        background="white", highlightthickness=1,
                                        highlightbackground="#c7ccd4")
        self.canvas_taglio.pack(fill=tk.BOTH, expand=True)
        self.canvas_taglio.bind("<Configure>", self._on_resize_taglio)

    def _build_tab_confronto(self):
        tab = ttk.Frame(self.notebook, padding=(8, 8))
        self.notebook.add(tab, text="Confronto normative")
        ttk.Label(tab, text="Confronto fra formulazioni normative — sezioni senza "
                            "armatura a taglio", style="Section.TLabel").pack(anchor="w")
        ttk.Label(tab, text="Seleziona una o più righe (Ctrl / Maiusc per la selezione "
                            "multipla): le formule adottate compaiono qui sotto.",
                  style="Ref.TLabel").pack(anchor="w", pady=(0, 6))

        pane = ttk.Panedwindow(tab, orient=tk.VERTICAL)
        pane.pack(fill=tk.BOTH, expand=True)

        top = ttk.Frame(pane)
        pane.add(top, weight=1)
        cols = ("norma", "vrd", "indice", "esito")
        self.tree = ttk.Treeview(top, columns=cols, show="headings",
                                 selectmode="extended", height=10)
        for cid, testo, larghezza, anchor, elastica in (
                ("norma", "Normativa / approccio", 290, "w", True),
                ("vrd", "VRd [kN]", 95, "e", False),
                ("indice", "Indice VEd,red/VRd", 125, "e", False),
                ("esito", "Esito", 190, "w", True)):
            self.tree.heading(cid, text=testo)
            self.tree.column(cid, width=int(larghezza * min(self.scala, 1.4)),
                             minwidth=int(larghezza * 0.6), anchor=anchor,
                             stretch=elastica)
        self.tree.tag_configure("ok", foreground=COL_OK)
        self.tree.tag_configure("nonok", foreground=COL_NO)
        self.tree.tag_configure("na", foreground=COL_NA)
        vs = ttk.Scrollbar(top, orient=tk.VERTICAL, command=self.tree.yview)
        self.tree.configure(yscrollcommand=vs.set)
        self.tree.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        vs.pack(side=tk.RIGHT, fill=tk.Y)
        self.tree.bind("<<TreeviewSelect>>", lambda e: self._mostra_formule_selezionate())

        self.det = ScrollFrame(pane)
        pane.add(self.det, weight=2)
        self._placeholder_dettaglio()

    def _placeholder_dettaglio(self):
        for w in self.det.inner.winfo_children():
            w.destroy()
        ttk.Label(self.det.inner, text="Nessuna formulazione selezionata.",
                  style="Ref.TLabel").pack(anchor="w", padx=6, pady=10)

    def _mostra_formule_selezionate(self):
        """Mostra, nella stessa scheda, le formule delle norme selezionate."""
        for w in self.det.inner.winfo_children():
            w.destroy()
        sel = self.tree.selection()
        if not sel:
            self._placeholder_dettaglio()
            return
        res = self._last_result or {}
        for iid in sel:
            n = norme.NORME_BY_ID.get(iid)
            if not n:
                continue
            box = ttk.Labelframe(self.det.inner, text=n["nome"], padding=(10, 8))
            box.pack(fill=tk.X, expand=False, padx=4, pady=6)
            ttk.Label(box, text=n["riferimento"], style="Ref.TLabel").pack(anchor="w")
            self._immagine_formula(box, n["id"], pady=(6, 6))
            if n.get("note"):
                ttk.Label(box, text=n["note"],
                          wraplength=int(620 * min(self.scala, 1.5))).pack(
                    anchor="w", pady=(0, 6))
            valori = next((v for v in res.get("confronto_id", []) if v["id"] == n["id"]), None)
            grid = ttk.Frame(box)
            grid.pack(anchor="w", fill=tk.X)
            ttk.Label(grid, text="Simbolo", style="Section.TLabel").grid(
                row=0, column=0, sticky="w", padx=(0, 12))
            ttk.Label(grid, text="Descrizione", style="Section.TLabel").grid(
                row=0, column=1, sticky="w")
            ttk.Label(grid, text="Valore", style="Section.TLabel").grid(
                row=0, column=2, sticky="e", padx=(16, 6))
            ttk.Label(grid, text="Unità", style="Section.TLabel").grid(
                row=0, column=3, sticky="w")
            riga = 1
            for s in n.get("simboli", []):
                etichetta, unit, descr = norme.SIMBOLI.get(s, (s, "", ""))
                ttk.Label(grid, text=etichetta).grid(row=riga, column=0, sticky="w",
                                                     padx=(0, 12))
                ttk.Label(grid, text=descr).grid(row=riga, column=1, sticky="w")
                ttk.Label(grid, text=fmt(res.get(s), 2), style="Value.TLabel",
                          anchor="e", width=14).grid(row=riga, column=2, sticky="e",
                                                     padx=(16, 6))
                ttk.Label(grid, text=unit).grid(row=riga, column=3, sticky="w")
                riga += 1
            if valori:
                esito = ("N/A — dato di input insufficiente" if not valori["valido"]
                         else ("VERIFICA OK" if valori["ok"] else "VERIFICA NON OK"))
                stile = ("Ref.TLabel" if not valori["valido"]
                         else ("OK.TLabel" if valori["ok"] else "NonOK.TLabel"))
                ttk.Label(box, text=f"VRd = {fmt(valori['VRd'], 2)} kN      "
                                    f"VEd,red/VRd = {fmt(valori['indice'], 2)}",
                          style="Value.TLabel").pack(anchor="w", pady=(8, 2))
                ttk.Label(box, text=esito, style=stile).pack(anchor="w")

    def _kv_row(self, parent, label, unit):
        row = ttk.Frame(parent)
        row.pack(fill=tk.X, pady=3)
        ttk.Label(row, text=label, width=42).pack(side=tk.LEFT)
        val = ttk.Label(row, text="-", style="Value.TLabel", width=16, anchor="e")
        val.pack(side=tk.LEFT)
        ttk.Label(row, text=unit).pack(side=tk.LEFT, padx=(6, 0))
        return val

    # ---------------------------------------------------------------- calcolo
    def _carica_valori(self, valori):
        for key, var in self.input_vars.items():
            if key in valori:
                var.set(fmt_input(valori[key]))
        self._recalculate()

    def _ripristina_iniziali(self):
        if not messagebox.askyesno(
                campi.APP_NAME,
                "Ripristinare i valori iniziali di tutti i dati di input?",
                parent=self):
            return
        self._carica_valori(DEFAULT_INPUTS)
        self._recalculate()
        self.status_var.set("Valori iniziali ripristinati")

    def _read_inputs(self):
        values, errori = {}, []
        for key, var in self.input_vars.items():
            try:
                values[key] = parse_number(var.get())
            except ValueError:
                etichetta = campi.INPUT_LABELS.get(key, (key, ""))[0]
                errori.append(etichetta.split("—")[0].strip() or key)
        if errori:
            raise InputError("Valori non numerici nei campi: " + ", ".join(errori))
        return values

    def _recalculate(self):
        try:
            inputs = self._read_inputs()
            res = calculate(inputs)
        except InputError as exc:
            self.status_var.set(f"Errore di input: {exc}")
            self.esito.svuota("DATI NON VALIDI")
            messagebox.showerror("Errore nei dati di input", str(exc))
            return
        except Exception as exc:                       # difesa generale GUI
            self.status_var.set("Errore imprevisto durante il calcolo")
            messagebox.showerror("Errore", f"{exc}\n\n{traceback.format_exc()}")
            return

        self._last_inputs = inputs
        self._last_result = res
        self._update_derived(res)
        self._update_senza(res)
        self._update_con(res)
        self._update_confronto(res)
        self._update_esito(res)
        self.status_var.set("Calcolo aggiornato — " +
                            datetime.now().strftime("%H:%M:%S") +
                            "".join(" — AVVISO: " + a for a in res.get("avvisi", [])))

    def _update_derived(self, res):
        for key, lbl in self.derived_labels.items():
            lbl.configure(text=fmt(res.get(key), campi.DECIMALI.get(key, 2)))
        self._disegna_sezione(res)

    def _update_esito(self, res):
        """Barre di sfruttamento del percorso NTC nella scheda Con armatura trasversale (stile mensole tozze)."""
        armata = res["Asw"] > 0
        righe = [riga("Senza armatura VRd,c [4.1.23]", res["VEd_red"], res["VRd_c"], "kN", eta=res["idx_57"],
                      ok=None if armata else res["esito_59"],
                      stato=("VRd,c SUFFICIENTE" if res["esito_59"] else "VRd,c INSUFFICIENTE") if armata else None)]
        if armata:
            if res["vicino_appoggio"]:
                righe += [riga("Staffe nel tratto 0,75 av [4.1.32]", res["VEd_red"], res["VR_432"], "kN", eta=res["idx_432"]),
                          riga("Biella VRcd con VEd [4.1.28]", res["VEd"], res["VRcd"], "kN"),
                          riga("Limite all’appoggio [4.1.33]", res["VEd"], res["VEd"] / res["limite_appoggio"] if res["limite_appoggio"] else None, "kN", eta=res["limite_appoggio"])]
            else:
                righe += [riga("Armatura VRsd [4.1.27]", res["VEd_red"], res["VRsd"], "kN"),
                          riga("Biella VRcd [4.1.28]", res["VEd_red"], res["VRcd"], "kN")]
            righe.append(riga("1 ≤ ctgθ ≤ 2,5 [4.1.25]", None, None, "—", ok=res["ctg_ok"], stato="OK" if res["ctg_ok"] else "NON OK"))
            ok = res["esito_67"]
        else:
            righe.append(riga("Armatura trasversale", None, None, "—", stato="ASSENTE"))
            ok = res["esito_59"]
        self.esito.mostra(righe, ok=ok)

    def _set_esito(self, label, ok, testo_ok, testo_no):
        label.configure(text=testo_ok if ok else testo_no,
                        style="OK.TLabel" if ok else "NonOK.TLabel")

    def _update_senza(self, res):
        self.lbl_VRdc.configure(text=fmt(res["VRd_c"]))
        self.lbl_VEdred1.configure(text=fmt(res["VEd_red"]))
        self.lbl_idx57.configure(text=fmt(res["idx_57"]))
        self._set_esito(self.lbl_esito59, res["esito_59"],
                        "VERIFICA SODDISFATTA — OK  (VRd,c ≥ VEd,red)",
                        "VERIFICA NON SODDISFATTA — NON OK  (VRd,c < VEd,red)")

    def _update_con(self, res):
        self.lbl_VRsd.configure(text=fmt(res["VRsd"]))
        self.lbl_VRcd.configure(text=fmt(res["VRcd"]))
        from angolo_equilibrio import theta_equilibrio
        angle=theta_equilibrio(res)
        self.lbl_theta_eq.configure(text=fmt(angle) if angle is not None else "Nessuna uguaglianza nei limiti")
        self.lbl_VRd.configure(text=fmt(res["VRd"]))
        self.lbl_idx65.configure(text=fmt(res["idx_65"]))
        self.lbl_ctgok.configure(text="OK" if res["ctg_ok"] else "NON OK")
        self.lbl_limite.configure(text=fmt(res["limite_appoggio"]))
        self._set_esito(self.lbl_esito67, res["esito_67"],
                        "VERIFICA SODDISFATTA — OK",
                        "VERIFICA NON SODDISFATTA — NON OK")
        self._disegna_curva_taglio(res)

    # ------------------------------------------------- disegni: sezione
    def _font_ui(self,size,weight="normal"):
        spec=("Segoe UI",size,weight)
        return self.monitor_adapter.font_for(spec) if hasattr(self,"monitor_adapter") else spec

    def _on_resize_sezione(self, event):
        self._disegna_sezione(self._last_result, event=event)

    def _disegna_sezione(self, res, event=None):
        canvas = self.canvas_sezione
        w = event.width if event is not None else canvas.winfo_width()
        h = event.height if event is not None else canvas.winfo_height()
        canvas.delete("all")
        if res is None or w < 20 or h < 20:
            return
        sez = punti_sezione(res)
        margin = 32 * self.scala
        top_margin = 26 * self.scala   # spazio per l'etichetta armatura in alto
        avail_w = w - 2 * margin
        avail_h = h - margin - top_margin
        if avail_w <= 1 or avail_h <= 1 or sez["bw"] <= 0 or sez["h"] <= 0:
            return
        scala_dis = min(avail_w / sez["bw"], avail_h / sez["h"])
        draw_w = sez["bw"] * scala_dis
        draw_h = sez["h"] * scala_dis
        off_x = (w - draw_w) / 2.0
        off_y = top_margin + (avail_h - draw_h) / 2.0

        def to_c(pt):
            x, y = pt
            return off_x + x * scala_dis, off_y + (sez["h"] - y) * scala_dis

        pts_cls = [v for p in sez["cls"] for v in to_c(p)]
        canvas.create_polygon(pts_cls, outline="#333333", fill="#eef1f5", width=2)

        pts_st = [v for p in sez["staffa"] for v in to_c(p)]
        canvas.create_line(*pts_st, fill="#b64a3c", width=2)

        raggio_px = max(3.5 * self.scala, (sez["phi_l"] / 2.0) * scala_dis)
        for p in sez["barre_tese"]:
            cx, cy = to_c(p)
            canvas.create_oval(cx - raggio_px, cy - raggio_px, cx + raggio_px, cy + raggio_px,
                               fill="#b64a3c", outline="")
        for p in sez["barre_superiori"]:
            cx, cy = to_c(p)
            canvas.create_oval(cx - raggio_px, cy - raggio_px, cx + raggio_px, cy + raggio_px,
                               fill="white", outline=COL_HEADER, width=1.5)

        font_dim = self._font_ui(8)
        canvas.create_text(w / 2.0, off_y + draw_h + 14 * self.scala,
                           text=f"bw = {sez['bw']:.0f} mm", font=font_dim)
        canvas.create_text(max(10, off_x - 18 * self.scala), off_y + draw_h / 2.0,
                           text=f"h = {sez['h']:.0f} mm", angle=90, font=font_dim)
        canvas.create_text(w / 2.0, 10 * self.scala,
                           text=(f"n°{sez['n_l']} ϕ{sez['phi_l']:.0f} — copriferro c={sez['c']:.0f} mm "
                                 f"— staffa ϕ{sez['phi_w']:.0f}"),
                           font=font_dim, fill="#5a6675")

    # ------------------------------------------------- disegni: curva taglio
    def _on_resize_taglio(self, event):
        self._disegna_curva_taglio(self._last_result, event=event)

    def _disegna_curva_taglio(self, res, event=None):
        canvas = self.canvas_taglio
        w = event.width if event is not None else canvas.winfo_width()
        h = event.height if event is not None else canvas.winfo_height()
        canvas.delete("all")
        if res is None or w < 40 or h < 40:
            return
        curva = curva_taglio_cottheta(res)
        canvas.create_text(12*self.scala,14*self.scala,text="VRsd: blu · VRcd: ocra · VRd: verde · VEd: rosso",anchor="w",font=self._font_ui(8))
        canvas.create_text(12*self.scala,33*self.scala,text=f"ctgθ={curva['cot_scelto']:.2f} · VRd={curva['VRd_scelto']:.1f} kN · VEd,red={curva['VEd_red']:.1f} kN",anchor='w',font=self._font_ui(7))
        xs = curva["cot_values"]

        margin_l = 62 * self.scala
        margin_r = 14 * self.scala
        margin_t = 62 * self.scala
        margin_b = 34 * self.scala
        plot_w = w - margin_l - margin_r
        plot_h = h - margin_t - margin_b
        if plot_w <= 1 or plot_h <= 1:
            return

        y_max = max(curva["vrsd_values"] + curva["vrcd_values"] + [curva["VEd_red"]]) * 1.08
        if y_max <= 0:
            y_max = 1.0
        y_min = 0.0
        x_min, x_max = xs[0], xs[-1]

        def to_px(x, y):
            px = margin_l + (x - x_min) / (x_max - x_min) * plot_w
            py = margin_t + (1.0 - (y - y_min) / (y_max - y_min)) * plot_h
            return px, py

        ox, oy = to_px(x_min, y_min)
        ox2, _ = to_px(x_max, y_min)
        _, oyt = to_px(x_min, y_max)
        canvas.create_line(ox, oy, ox2, oy, fill="#333333")
        canvas.create_line(ox, oy, ox, oyt, fill="#333333")

        font_ax = self._font_ui(7)
        for xv in (x_min, (x_min + x_max) / 2.0, x_max):
            px, py = to_px(xv, y_min)
            canvas.create_text(px, py + 11 * self.scala, text=f"{xv:.2f}", font=font_ax)
        canvas.create_text((ox + ox2) / 2.0, h - 6 * self.scala, text="ctgθ",
                           font=("Segoe UI", max(7, int(8 * self.scala)), "italic"))
        for frac in (0.0, 0.5, 1.0):
            yv = y_min + frac * (y_max - y_min)
            px, py = to_px(x_min, yv)
            canvas.create_text(px - 6 * self.scala, py, text=f"{yv:.0f}", anchor="e", font=font_ax)
        canvas.create_text(11 * self.scala, (oyt + oy) / 2.0, text="kN",
                           angle=90, font=("Segoe UI", max(7, int(8 * self.scala)), "italic"))

        def disegna_curva(yvals, colore, spessore=2):
            pts = []
            for xv, yv in zip(xs, yvals):
                pts.extend(to_px(xv, yv))
            canvas.create_line(*pts, fill=colore, width=max(1,spessore*self.scala))

        disegna_curva(curva["vrsd_values"], COL_ACCENT)
        disegna_curva(curva["vrcd_values"], "#b36b00")
        disegna_curva(curva["vrd_values"], COL_OK, spessore=3)

        _, py_ved = to_px(x_min, curva["VEd_red"])
        canvas.create_line(ox, py_ved, ox2, py_ved, fill=COL_NO, dash=(3, 2))
        canvas.create_text(ox2, py_ved - 9 * self.scala,
                           text="",
                           anchor="e", font=font_ax, fill=COL_NO)

        cx, cy = to_px(curva["cot_scelto"], curva["VRd_scelto"])
        canvas.create_line(cx, oy, cx, cy, fill="#333333", dash=(2, 2))
        canvas.create_oval(cx - 4, cy - 4, cx + 4, cy + 4, fill="#b64a3c", outline="")
        vicino_bordo_dx = cx > margin_l + plot_w * 0.75
        canvas.create_text(cx - 6 if vicino_bordo_dx else cx + 6, cy - 6,
                           text="",
                           anchor="e" if vicino_bordo_dx else "w",
                           font=self._font_ui(7,"bold"))

    def _update_confronto(self, res):
        selezione = set(self.tree.selection())
        self.tree.delete(*self.tree.get_children())
        for v in res["confronto_id"]:
            if not v["valido"]:
                esito, tag = "N/A — dati insufficienti", "na"
            elif v["ok"]:
                esito, tag = "OK", "ok"
            else:
                esito, tag = "NON OK", "nonok"
            self.tree.insert("", tk.END, iid=v["id"],
                             values=(v["nome"], fmt(v["VRd"], 2),
                                     fmt(v["indice"], 2), esito), tags=(tag,))
        rimaste = [i for i in selezione if self.tree.exists(i)]
        if rimaste:
            self.tree.selection_set(rimaste)
        self._mostra_formule_selezionate()

    # --------------------------------------------------- dati: salva / apri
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
            initialfile="verifica_taglio" + campi.ESTENSIONE_PROGETTO,
            filetypes=[("Dati verifica taglio", "*" + campi.ESTENSIONE_PROGETTO),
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
            "identificazione": {k: v.get() for k, v in self.meta_vars.items()},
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
            filetypes=[("Dati verifica taglio", "*" + campi.ESTENSIONE_PROGETTO),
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
        for key, var in self.meta_vars.items():
            var.set(str(dati.get("identificazione", {}).get(key, "")))
        self._file_corrente = path
        self._dirty = False
        self.title(self._titolo_finestra())
        self._recalculate()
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
            return
        path = filedialog.asksaveasfilename(
            defaultextension=".csv", filetypes=[("File CSV", "*.csv")],
            title="Esporta risultati in CSV", initialfile="risultati_taglio.csv")
        if not path:
            return
        res = self._last_result
        try:
            with open(path, "w", newline="", encoding="utf-8-sig") as f:
                w = csv.writer(f, delimiter=";")
                w.writerow([campi.APP_NAME, campi.AUTORE])
                w.writerow(["Data", datetime.now().strftime("%d/%m/%Y %H:%M")])
                for k, v in self.meta_vars.items():
                    if v.get():
                        w.writerow([k.capitalize(), v.get()])
                w.writerow([])
                w.writerow(["Dato di input", "Valore", "Unita"])
                for _sez, lista in campi.INPUT_SECTIONS:
                    for key, label, unit in lista:
                        w.writerow([label, fmt_auto(self._last_inputs.get(key)), unit])
                w.writerow([])
                w.writerow(["Parametro derivato", "Valore", "Unita"])
                for key, label, unit in campi.DERIVED_LABELS:
                    w.writerow([label, fmt(res.get(key), campi.DECIMALI.get(key, 2)), unit])
                w.writerow([])
                w.writerow(["VRd,c [kN]", fmt(res["VRd_c"])])
                w.writerow(["Indice VEd,red/VRd,c", fmt(res["idx_57"])])
                w.writerow(["Esito senza armatura", "OK" if res["esito_59"] else "NON OK"])
                w.writerow(["VRsd [kN]", fmt(res["VRsd"])])
                w.writerow(["VRcd [kN]", fmt(res["VRcd"])])
                w.writerow(["VRd [kN]", fmt(res["VRd"])])
                w.writerow(["Indice VEd,red/VRd", fmt(res["idx_65"])])
                w.writerow(["Esito con armatura", "OK" if res["esito_67"] else "NON OK"])
                w.writerow([])
                w.writerow(list(campi.COMPARISON_HEADERS))
                for v in res["confronto_id"]:
                    esito = "N/A" if not v["valido"] else ("OK" if v["ok"] else "NON OK")
                    w.writerow([v["nome"], fmt(v["VRd"], 2), fmt(v["indice"], 2), esito])
            self.status_var.set(f"Risultati esportati in {path}")
        except OSError as exc:
            messagebox.showerror("Errore esportazione", str(exc))

    def _export_word(self):
        if not self._last_result:
            return
        selezione = list(self.tree.selection())
        solo_selezionate = False
        if selezione and len(selezione) < len(norme.NORME_CONFRONTO):
            solo_selezionate = messagebox.askyesno(
                "Relazione di calcolo",
                f"Dettagliare nella relazione solo le {len(selezione)} formulazioni "
                "selezionate?\n\nSi = solo quelle selezionate\n"
                "No = tutte le formulazioni")
        path = filedialog.asksaveasfilename(
            defaultextension=".docx",
            filetypes=[("Documento Word", "*.docx")],
            title="Esporta relazione di calcolo",
            initialfile="Relazione_verifica_taglio.docx")
        if not path:
            return
        try:
            from relazione import esporta_relazione
            esporta_relazione(
                path,
                self._last_inputs,
                self._last_result,
                intestazione={k: v.get() for k, v in self.meta_vars.items()},
                norme_selezionate=selezione if solo_selezionate else None)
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
            "Verifica a taglio di sezioni in cemento armato con confronto fra "
            f"{len(norme.NORME_CONFRONTO)} formulazioni normative "
            "(NTC 2018, EC2 2005 ed EC2:2023, DM 204, ACI 318-14, fib Model Code "
            "2010 e 2020, FD P 18-717, SIA 262, CSA A23.3, JSCE 2007).\n\n"
            "Applicazione autonoma: nessuna installazione o libreria esterna "
            "richiesta. I dati inseriti possono essere salvati in file "
            f"{campi.ESTENSIONE_PROGETTO} e riaperti in seguito.")


def main():
    abilita_alta_risoluzione()
    app = ShearCheckApp()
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
