# -*- coding: utf-8 -*-
"""Riquadro dell'esito finale delle verifiche, nello stile di VerificaMensoleTozze.

Modulo comune ai programmi di verifica della serie (file identico in ogni programma).
Mostra il titolo VERIFICA SODDISFATTA / NON SODDISFATTA, lo sfruttamento massimo con la
verifica che governa e una tabella: verifica, sollecitazione, resistenza, unità,
sfruttamento in %, barra ed esito. Non esegue calcoli: riceve le righe dal programma.
barre_esito() crea la variante compatta (verifica, barra, percentuale, esito) da porre in
cima a una scheda di risultati già esistente, senza aggiungere schede al notebook.

Ogni riga è un dizionario con:
  label     testo della verifica
  domanda   sollecitazione (numero o None)
  capacita  resistenza o limite (numero o None)
  unita     unità di misura ('—' per i rapporti)
  eta       sfruttamento domanda/capacità (None se non applicabile)
  ok        True, False oppure None (verifica non richiesta o non eseguita)
  dec       decimali per sollecitazione e resistenza (facoltativo, 2)
  stato     testo dell'esito quando ok è None (facoltativo, es. 'NON RICHIESTA')
"""
import math
import tkinter as tk
from tkinter import ttk

OK = '#0a7a2a'
NO = '#b30000'
NA = '#6f7782'


def numero(v, dec=2):
    """Numero con virgola decimale e punto per le migliaia; '—' se assente."""
    if v is None or isinstance(v, str):
        return '—' if v is None else v
    try:
        v = float(v)
    except (TypeError, ValueError):
        return str(v)
    if not math.isfinite(v):
        return '—'
    return f'{v:,.{dec}f}'.replace(',', 'X').replace('.', ',').replace('X', '.')


def riga(label, domanda, capacita, unita, dec=2, eta=None, ok=None, stato=None):
    """Riga di verifica: se eta non è dato vale domanda/capacità; ok vale eta ≤ 1."""
    if eta is None and domanda is not None and capacita is not None and stato is None:
        try:
            eta = (abs(domanda) / capacita) if capacita > 0 else (0.0 if domanda == 0 else float('inf'))
        except (TypeError, ValueError):
            eta = None
    if ok is None and eta is not None and stato is None:
        ok = eta <= 1 + 1e-12
    return dict(label=label, domanda=domanda, capacita=capacita, unita=unita, eta=eta, ok=ok, dec=dec, stato=stato)


class PannelloEsito(ttk.Frame):
    def __init__(self, parent, titolo='Verifiche — sfruttamento', compatto=False, **kw):
        super().__init__(parent, **kw)
        try:
            self.scala = max(1.0, self.winfo_fpixels('1i') / 96)
        except tk.TclError:
            self.scala = 1.0
        # compatto: solo barre (verifica, barra, percentuale, esito) da inserire in una scheda esistente
        self.compatto = compatto
        self.esito = ttk.Label(self, text='-', font=('Segoe UI', 13 if not compatto else 10, 'bold'))
        self.governa = ttk.Label(self, text='', font=('Segoe UI', 10, 'italic'))
        if not compatto:
            self.esito.pack(anchor='w', pady=(0, 2))
            self.governa.pack(anchor='w', pady=(0, 8))
        self.box = ttk.Labelframe(self, text=titolo, padding=10 if not compatto else (10, 6))
        self.box.pack(fill='x')
        self.righe = []
        self._wl0 = 230  # a capo massimo della prima colonna (px a 96 dpi)
        self._celle = {}  # (riga, colonna) -> widget riusato: nessun widget distrutto a ogni ricalcolo
        self._rif = {}  # prima etichetta normale e in grassetto: riferimento del font per le celle nuove


    def _cella(self, r, c, tipo='label', **kw):
        """Restituisce il widget della cella, creandolo una sola volta (gli adattatori DPI ne conservano il font)."""
        w = self._celle.get((r, c))
        if w is None or not w.winfo_exists() or (tipo == 'barra') != isinstance(w, tk.Canvas):
            if w is not None and w.winfo_exists():
                w.destroy()
            if tipo == 'barra':
                w = tk.Canvas(self.box, bg='white', highlightthickness=1, highlightbackground='#c7ccd4')
            else:
                f = kw.pop('font', None)
                tipo_f = 'grassetto' if f else 'normale'
                rif = self._rif.get(tipo_f)
                if rif is not None and rif.winfo_exists():
                    f = rif.cget('font')  # stesso font delle celle già adattate al monitor
                w = ttk.Label(self.box, font=f or ('Segoe UI', 10))
                if rif is None or not rif.winfo_exists():
                    self._rif[tipo_f] = w
            self._celle[(r, c)] = w
        kw.pop('font', None)
        if kw:
            w.configure(**kw)
        return w

    def adatta(self, larghezza=None):
        """Restringe l'a capo della colonna Verifica/Controllo perché la tabella stia nella larghezza disponibile."""
        if larghezza:
            self._larghezza = larghezza
        L = getattr(self, '_larghezza', None)
        col0 = [w for (r, c), w in self._celle.items() if c == 0 and r > 0 and w.winfo_exists() and w.winfo_manager()]
        if not L or not col0:
            return
        self.update_idletasks()
        altre = self.box.winfo_reqwidth() - max(w.winfo_reqwidth() for w in col0)
        disp = L - round(44 * self.scala) - altre
        wl = max(round(110 * self.scala), min(round(self._wl0 * self.scala), round(disp)))
        for w in col0:
            if int(str(w.cget('wraplength')) or 0) != wl:
                w.configure(wraplength=wl)

    def _nascondi(self, usate):
        for k, w in self._celle.items():
            if k not in usate and w.winfo_exists():
                w.grid_remove()

    def _intestazione(self, usate, colonne=None):
        domanda, capacita = colonne or ('Sollecitazione', 'Resistenza')
        for j, t in enumerate(['Verifica', domanda, capacita, 'Unità', 'Sfruttamento', '', 'Esito']):
            self._cella(0, j, font=('Segoe UI', 10, 'bold'), text=t).grid(
                row=0, column=j, sticky='w' if j in (0, 3, 6) else 'e', padx=(0 if j == 0 else 8, 0), pady=(0, 4))
            usate.add((0, j))

    def svuota(self, testo='Dati incompleti o non validi'):
        self._nascondi(set())
        self.righe = []
        self.esito.configure(text=testo, foreground=NO)
        self.governa.configure(text='')
        if self.compatto and not self.esito.winfo_manager():
            self.esito.pack(anchor='w', pady=(0, 4), before=self.box)

    def _mostra_barre(self, righe):
        """Modalità compatta: per ogni verifica nome, barra verde/rossa, percentuale ed esito."""
        if self.esito.winfo_manager():
            self.esito.pack_forget()
        usate = set()
        self.righe = list(righe)
        bw = round(160 * self.scala); bh = round(12 * self.scala)
        for i, r in enumerate(self.righe, start=1):
            eta = r.get('eta')
            col = OK if r.get('ok') else NO if r.get('ok') is False else NA
            self._cella(i, 0, text=r['label'], anchor='w', foreground='', justify='left',
                        wraplength=round(230 * self.scala)).grid(row=i, column=0, sticky='w', pady=2)
            bar = self._cella(i, 1, 'barra', width=bw, height=bh)
            bar.delete('all')
            bar.grid(row=i, column=1, padx=(10, 0))
            if eta is not None and r.get('ok') is not None:
                f = 1.0 if not math.isfinite(eta) else max(0.0, min(1.0, eta))
                bar.create_rectangle(0, 0, max(1, f * bw), bh + 2, fill=col, outline='')
            pc = (numero(100 * eta, 1) + ' %') if eta is not None and math.isfinite(eta) else '—'
            self._cella(i, 2, font=('Segoe UI', 10, 'bold'), text=pc, foreground=col, anchor='e',
                        wraplength=0).grid(row=i, column=2, sticky='e', padx=(10, 0))
            stato = r.get('stato') or ('OK' if r.get('ok') else 'NON OK' if r.get('ok') is False else '—')
            self._cella(i, 3, font=('Segoe UI', 10, 'bold'), text=stato, foreground=col,
                        wraplength=round(165 * self.scala), justify='left').grid(
                row=i, column=3, sticky='w', padx=(10, 0))
            usate.update({(i, 0), (i, 1), (i, 2), (i, 3)})
        self._nascondi(usate)
        self._wl0 = 230
        self.adatta()

    def mostra(self, righe, ok=None, titolo_ok='VERIFICA SODDISFATTA', titolo_no='VERIFICA NON SODDISFATTA', colonne=None):
        """Mostra le righe; ok è l'esito globale (se None: tutte le righe con ok non None soddisfatte).
        colonne: intestazioni facoltative di domanda e capacità, es. ('Richiesta', 'Disponibile')."""
        if self.compatto:
            return self._mostra_barre(righe)
        usate = set()
        self._intestazione(usate, colonne)
        self.righe = list(righe)
        bw = round(100 * self.scala); bh = round(12 * self.scala)
        for i, r in enumerate(self.righe, start=1):
            dec = r.get('dec', 2)
            eta = r.get('eta')
            testi = [r['label'], numero(r.get('domanda'), dec), numero(r.get('capacita'), dec), r.get('unita', ''),
                     (numero(100 * eta, 1) + ' %') if eta is not None and math.isfinite(eta) else '—']
            for j, t in enumerate(testi):
                self._cella(i, j, text=t, anchor='w' if j in (0, 3) else 'e', foreground='',
                            wraplength=round(230 * self.scala) if j == 0 else 0).grid(
                    row=i, column=j, sticky='w' if j in (0, 3) else 'e', padx=(0 if j == 0 else 8, 0), pady=2)
                usate.add((i, j))
            col = OK if r.get('ok') else NO if r.get('ok') is False else NA
            bar = self._cella(i, 5, 'barra', width=bw, height=bh)
            bar.delete('all')
            bar.grid(row=i, column=5, padx=(8, 0))
            usate.add((i, 5))
            if eta is not None and r.get('ok') is not None:
                f = 1.0 if not math.isfinite(eta) else max(0.0, min(1.0, eta))
                bar.create_rectangle(0, 0, max(1, f * bw), bh + 2, fill=col, outline='')
            stato = r.get('stato') or ('OK' if r.get('ok') else 'NON OK' if r.get('ok') is False else '—')
            self._cella(i, 6, font=('Segoe UI', 10, 'bold'), text=stato, foreground=col,
                        wraplength=round(165 * self.scala), justify='left').grid(
                row=i, column=6, sticky='w', padx=(8, 0))
            usate.add((i, 6))
        self._nascondi(usate)
        self._wl0 = 230
        self.adatta()
        valutate = [r for r in self.righe if r.get('ok') is not None]
        if ok is None:
            ok = bool(valutate) and all(r['ok'] for r in valutate)
        self.esito.configure(text=titolo_ok if ok else titolo_no, foreground=OK if ok else NO)
        con_eta = [r for r in valutate if r.get('eta') is not None]
        if con_eta:
            g = max(con_eta, key=lambda r: r['eta'] if math.isfinite(r['eta']) else float('inf'))
            self.governa.configure(text='Sfruttamento massimo ' + (numero(100 * g['eta'], 1) + ' %' if math.isfinite(g['eta']) else 'non finito')
                                   + ' — ' + g['label'])
        else:
            self.governa.configure(text='')

    def mostra_controlli(self, controlli, ok, titolo=None):
        """Variante per controlli di dettaglio senza sollecitazione/resistenza (indici con versi diversi).

        controlli: dizionari con label, indice (numero o None), condizione (testo), ok (True/False/None),
        stato (testo dell'esito). Nessuna barra: l'indice non è uno sfruttamento omogeneo.
        """
        usate = set()
        for j, t in enumerate(['Controllo', 'Indice', 'Condizione richiesta', 'Esito']):
            self._cella(0, j, font=('Segoe UI', 10, 'bold'), text=t).grid(
                row=0, column=j, sticky='e' if j == 1 else 'w', padx=(0 if j == 0 else 12, 0), pady=(0, 4))
            usate.add((0, j))
        self.righe = list(controlli)
        for i, r in enumerate(self.righe, start=1):
            col = OK if r.get('ok') else NO if r.get('ok') is False else NA
            for j, (t, wl) in enumerate([(r['label'], 260), (numero(r.get('indice'), 2), 0), (r.get('condizione', ''), 300)]):
                self._cella(i, j, text=t, wraplength=round(wl * self.scala) if wl else 0, justify='left', foreground='').grid(
                    row=i, column=j, sticky='e' if j == 1 else 'w', padx=(0 if j == 0 else 12, 0), pady=2)
                usate.add((i, j))
            self._cella(i, 3, font=('Segoe UI', 10, 'bold'),
                        text=r.get('stato') or ('OK' if r.get('ok') else 'NON OK' if r.get('ok') is False else '—'),
                        foreground=col).grid(row=i, column=3, sticky='w', padx=(12, 0))
            usate.add((i, 3))
        self._nascondi(usate)
        self._wl0 = 260
        self.adatta()
        self.esito.configure(text=titolo or ('VERIFICA SODDISFATTA' if ok else 'VERIFICA NON SODDISFATTA'),
                             foreground=OK if ok else NO)
        n_no = sum(1 for r in self.righe if r.get('ok') is False)
        n_ok = sum(1 for r in self.righe if r.get('ok'))
        n_na = len(self.righe) - n_no - n_ok
        self.governa.configure(text=f'{n_ok} controlli soddisfatti, {n_no} non soddisfatti, {n_na} dichiarazioni o non applicabili')


def barre_esito(parent, titolo='Sfruttamento delle verifiche', **pack):
    """Inserisce le barre di sfruttamento in cima a una scheda esistente (sopra i widget già presenti)."""
    pannello = PannelloEsito(parent, titolo=titolo, compatto=True)
    opz = dict(fill='x', pady=(0, 8))
    opz.update(pack)
    figli = [w for w in parent.pack_slaves() if w is not pannello]
    if figli and 'before' not in opz and 'after' not in opz:
        opz['before'] = figli[0]
    pannello.pack(**opz)
    return pannello


def scheda_esito(notebook, testo='Esito', indice=0, bg=None, titolo='Verifiche — sfruttamento'):
    """Aggiunge al notebook una scheda scorrevole con il pannello dell'esito e lo restituisce."""
    outer = ttk.Frame(notebook)
    if indice is None or indice >= len(notebook.tabs()):
        notebook.add(outer, text=testo)
    else:
        notebook.insert(indice, outer, text=testo)
    if bg is None:
        bg = ttk.Style(notebook).lookup('TFrame', 'background') or '#f4f6f9'
    canv = tk.Canvas(outer, bg=bg, highlightthickness=0)
    sb = ttk.Scrollbar(outer, orient='vertical', command=canv.yview)
    pannello = PannelloEsito(canv, titolo=titolo, padding=10)
    win = canv.create_window((0, 0), window=pannello, anchor='nw')
    canv.configure(yscrollcommand=sb.set)
    pannello.bind('<Configure>', lambda e: canv.configure(scrollregion=canv.bbox('all')))
    canv.bind('<Configure>', lambda e: (canv.itemconfigure(win, width=e.width), pannello.adatta(e.width)))
    canv.pack(side='left', fill='both', expand=True)
    sb.pack(side='right', fill='y')
    pannello.scheda = outer
    pannello.canvas = canv
    return pannello
