"""Adattamento automatico DPI e area di lavoro, senza cambiare Windows."""
import sys,math
import tkinter as tk
from tkinter import font as tkfont,ttk
from monitor_dpi import MonitorWindows,scala_monitor

class AdattamentoTaglio:
    def __init__(self,root):
        self.root=root;self.fonts={};self.scale=1.;self.signature=None;self.after_id=None
        self.styles={};self.logos=[]
        self.walk(root)
        style=ttk.Style(root)
        for name in ('.','TNotebook.Tab','Treeview.Heading','TLabelframe.Label','HeaderTitle.TLabel','HeaderAuthor.TLabel','HeaderSub.TLabel',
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
            if str(widget.cget('image'))==str(self.root._images.get('logo','NO_LOGO')):self.logos.append(widget)
        except tk.TclError:pass
        for child in widget.winfo_children():self.walk(child)
    def apply(self,dpi,work):
        root=self.root;scale=scala_monitor(dpi,work);self.scale=scale;root.scala=scale;root.hidpi=scale>=1.35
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
            import campi
            image=tk.PhotoImage(master=root,file=campi.resource_path('assets','logo64.png'))
            target=max(16,round(32*scale));gcd=math.gcd(target,64)
            self.logo=image.zoom(target//gcd).subsample(64//gcd)
            for widget in self.logos:widget.configure(image=self.logo)
        root.minsize(min(round(950*scale),work[2]-work[0]-20),min(round(600*scale),work[3]-work[1]-50))
        root.canvas_taglio.configure(height=round(260*scale));root.canvas_sezione.configure(height=round(260*scale))
        root.update_idletasks()
        for widget in root.input_rows.values():
            if widget.winfo_class()=='TEntry':widget.xview_moveto(0.)
        left=root.left_inputs
        root.larghezza_input=left.inner.winfo_reqwidth()+left.scroll.winfo_reqwidth()+round(16*scale)
        left.canvas.configure(width=root.larghezza_input-left.scroll.winfo_reqwidth())
        root._posiziona_divisorio(root.larghezza_input)
        if self.provider:self.provider.fit(work,scale)
        for cid,base in [('norma',290),('vrd',95),('indice',125),('esito',190)]:root.tree.column(cid,width=round(base*scale),minwidth=round(base*.6*scale))
        self.refresh_formulas()
        root._disegna_sezione(root._last_result);root._disegna_curva_taglio(root._last_result)
    def refresh_formulas(self):
        import os,campi
        alive=[];cache={}
        for widget,fid in self.root._formula_widgets:
            if not widget.winfo_exists():continue
            alive.append((widget,fid))
            if fid not in cache:
                level=min((100,125,150,175,200,250,300),key=lambda n:abs(n-self.scale*100))
                path=campi.resource_path('assets','formule',f'{fid}@{level}dpi.png')
                if not os.path.isfile(path):path=campi.formula_image(fid,hidpi=self.scale>=1.35)
                image=tk.PhotoImage(master=self.root,file=path)
                if self.scale<.9:image=image.zoom(3).subsample(4)
                cache[fid]=image
            widget.configure(image=cache[fid])
        self.formula_images=cache;self.root._formula_widgets=alive
    def poll(self):
        root=self.root
        try:
            state=self.provider.read() if self.provider else (0,96,(0,0,root.winfo_screenwidth(),root.winfo_screenheight()))
            if state and state!=self.signature:self.signature=state;self.apply(state[1],state[2])
            self.after_id=root.after(300,self.poll)
        except tk.TclError:return
    def stop(self):
        if self.after_id:self.root.after_cancel(self.after_id);self.after_id=None
