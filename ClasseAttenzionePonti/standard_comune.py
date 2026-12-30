"""Componenti comuni della serie 2026-10-30, revisione 1."""
import tkinter as tk
from tkinter import ttk,font

class FixedInputPane(ttk.Frame):
    """Due colonne senza separatore; API minima per gli adattatori DPI esistenti."""
    def __init__(self,parent,orient=None,**kw):
        super().__init__(parent,**kw);self._panes=[];self._width=None
        self.rowconfigure(0,weight=1);self.columnconfigure(1,weight=1)
    def add(self,child,weight=0,**kw):
        col=len(self._panes);self._panes.append(child)
        child.grid(row=0,column=col,sticky='nsew',padx=(0,8) if col==0 else 0)
        self.columnconfigure(col,weight=0 if col==0 else max(1,weight))
    def panes(self):return tuple(str(w) for w in self._panes)
    def sashpos(self,index,value=None):
        if index!=0:raise tk.TclError('Questo layout contiene due colonne')
        if value is not None:
            self._width=max(1,int(value));self.columnconfigure(0,minsize=self._width)
        self.update_idletasks()
        return self._panes[0].winfo_width() if self._panes else 0

def widgets(root):
    for child in root.winfo_children():
        yield child
        if not isinstance(child,tk.Toplevel):yield from widgets(child)

def standardizza(app):
    root=getattr(app,'root',app)
    if not isinstance(root,tk.Misc):return
    root._standard_app=app
    # I controlli rimangono vivi per gli adattatori DPI storici, ma non occupano spazio.
    allowed=('calcola','apri','salva','esporta','relazione','−','+','adatta')
    for frame in list(widgets(root)):
        children=frame.winfo_children()
        buttons=[w for w in children if isinstance(w,(ttk.Button,tk.Button))]
        if buttons and all(str(w.cget('text')).lower().startswith(allowed) for w in buttons):
            if all(isinstance(w,(ttk.Button,tk.Button,ttk.Label,tk.Label)) for w in children):
                if frame.winfo_manager()=='pack':frame.pack_forget()
                elif frame.winfo_manager()=='grid':frame.grid_remove()
    def menus(menu):
        end=menu.index('end')
        for i in range(end if end is not None else -1,-1,-1):
            if menu.type(i)=='cascade':menus(root.nametowidget(menu.entrycget(i,'menu')))
            elif menu.type(i)=='command' and 'ripristina' in menu.entrycget(i,'label').lower():menu.delete(i)
    if root.cget('menu'):menus(root.nametowidget(root.cget('menu')))
    for w in widgets(root):
        if isinstance(w,(tk.Entry,ttk.Entry)):w.configure(justify='left')
        if isinstance(w,ttk.Notebook):
            for tab in w.tabs():
                if 'not' in w.tab(tab,'text').lower() and 'riferiment' in w.tab(tab,'text').lower():w.forget(tab)
    # Nasconde una scrollbar solo quando l'intero intervallo è già visibile.
    for w in widgets(root):
        if isinstance(w,ttk.Scrollbar) and w.winfo_manager()=='pack':
            info=w.pack_info().copy();info.pop('in',None)
            def set_range(first,last,bar=w,layout=info):
                bar.set(first,last)
                full=float(first)<=0 and float(last)>=1
                if full and bar.winfo_manager():bar.pack_forget()
                elif not full and not bar.winfo_manager():bar.pack(**layout)
            command=w.cget('command')
            if command:
                # La prima parola è il percorso widget nei comandi canvas/treeview.
                name=str(command).split()[0]
                try:
                    owner=root.nametowidget(name)
                    owner.configure(**{('xscrollcommand' if str(w.cget('orient'))=='horizontal' else 'yscrollcommand'):set_range})
                except (KeyError,tk.TclError):pass
    root._standard_applied=True
