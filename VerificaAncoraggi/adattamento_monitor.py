"""Adattamento automatico DPI e area di lavoro, senza cambiare Windows."""
import sys,math,os
import tkinter as tk
from tkinter import font as tkfont,ttk
from monitor_dpi import MonitorWindows,scala_monitor

class AdattamentoAncoraggi:
    def __init__(self,root):
        self.root=root;self.fonts={};self.scale=1.;self.signature=None;self.after_id=None
        self.styles={};self.logos=[]
        self.walk(root)
        style=ttk.Style(root)
        for name in ('.','TNotebook.Tab','TLabelframe.Label','HeaderTitle.TLabel','HeaderAuthor.TLabel','HeaderSub.TLabel',
                     'Section.TLabel','TNotebook.Tab','Treeview.Heading','Ref.TLabel','Value.TLabel','Big.TLabel','OK.TLabel','NonOK.TLabel','Treeview'):
            spec=style.lookup(name,'font')
            if spec:self.styles[name]=self.font_for(spec)
        for name in ('TkDefaultFont','TkTextFont','TkMenuFont','TkHeadingFont','TkTooltipFont','TkFixedFont'):
            try:
                f=tkfont.nametofont(name,root=root);self.fonts[('named',name)]=(f,abs(f.cget('size')))
            except tk.TclError:pass
        try:self.provider=MonitorWindows(root) if sys.platform=='win32' else None
        except (OSError,AttributeError):self.provider=None
        root.bind('<Destroy>',lambda e:self.stop() if e.widget is root else None,add='+')
        self.poll()
    def font_for(self,spec):
        key=str(spec)
        if key not in self.fonts:
            f=tkfont.Font(root=self.root,font=spec);size=f.cget('size');points=size if size>0 else abs(size)*72/96
            self.fonts[key]=(f,points);f.configure(size=-max(1,round(points*96/72*self.scale)))
        return self.fonts[key][0]
    def walk(self,widget):
        try:
            spec=widget.cget('font')
            if spec:widget.configure(font=self.font_for(spec))
        except tk.TclError:pass
        try:
            if str(widget.cget('image'))==str(self.root.logo):self.logos.append(widget)
        except tk.TclError:pass
        for child in widget.winfo_children():self.walk(child)
    def apply(self,dpi,work):
        root=self.root;scale=scala_monitor(dpi,work);self.scale=scale;root.scala=scale;root.scale=scale
        root.tk.call('tk','scaling',scale*96/72)
        for f,points in self.fonts.values():f.configure(size=-max(1,round(points*96/72*scale)))
        style=ttk.Style(root)
        for name,f in self.styles.items():style.configure(name,font=f)
        style.configure('Input.TEntry',padding=(max(6,round(8*scale)),max(2,round(3*scale))))
        style.configure('Input.TCombobox',padding=(max(6,round(8*scale)),max(2,round(3*scale))))
        style.configure('Toolbar.TButton',padding=(round(10*scale),round(5*scale)))
        style.configure('TScrollbar',arrowsize=max(10,round(15*scale)))
        style.configure('Treeview',rowheight=round(26*scale))
        for row in ('RowEven.TLabel','RowOdd.TLabel'):style.configure(row,padding=(round(7*scale),round(4*scale)))
        if self.logos:
            image=tk.PhotoImage(master=root,file=os.path.join(getattr(sys,'_MEIPASS',os.path.dirname(__file__)),'assets','logo_64.png'))
            target=max(16,round(32*scale));gcd=math.gcd(target,64)
            self.logo=image.zoom(target//gcd).subsample(64//gcd)
            for widget in self.logos:widget.configure(image=self.logo)
        root.fit_inputs()
        for tree in list(root.trees.values())+[root.intertree]:root.size_result_columns(tree)
        root.minsize(min(round(950*scale),work[2]-work[0]-20),min(round(600*scale),work[3]-work[1]-50))
        root.update_idletasks()
        width=max(page.inner.winfo_reqwidth()+page.scroll.winfo_reqwidth() for page in root.input_pages)+round(12*scale)
        for page in root.input_pages:page.canvas.configure(width=width-page.scroll.winfo_reqwidth())
        root.main.sashpos(0,width)
        if self.provider:self.provider.fit(work,scale)
        root.redraw()
    def poll(self):
        root=self.root
        try:
            state=self.provider.read() if self.provider else (0,96,(0,0,root.winfo_screenwidth(),root.winfo_screenheight()))
            if state and state!=self.signature:self.signature=state;self.apply(state[1],state[2])
            self.after_id=root.after(300,self.poll)
        except tk.TclError:return
    def stop(self):
        if self.after_id:self.root.after_cancel(self.after_id);self.after_id=None
