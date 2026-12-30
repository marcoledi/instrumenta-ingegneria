"""Scala indipendente dei controlli nelle diverse finestre e monitor."""
import tkinter as tk
from tkinter import ttk,font
from monitor_dpi import MonitorWindows,scala_monitor

class MonitorAdapter:
    def __init__(self,window):
        self.window=window;self.last=None;self.fonts=[];self.job=None
        try:self.provider=MonitorWindows(window)
        except (OSError,AttributeError):self.provider=None
        def visit(w):
            if w is not window and isinstance(w,tk.Toplevel):return
            try:
                name=w.cget('font') or 'TkDefaultFont'
                f=font.Font(root=window,font=name).actual()
                size=f['size'];pixels=abs(size) if size<0 else size*96/72
                self.fonts.append((w,f,pixels,None))
            except tk.TclError:
                if isinstance(w,(ttk.Button,ttk.Labelframe,ttk.Notebook)):
                    cls=w.winfo_class();base=w.cget('style') or cls;style=f'M{id(window)}.{base}'
                    w.configure(style=style)
                    self.fonts.append((w,{'family':'Segoe UI','weight':'normal','slant':'roman'},13.333,style))
            for child in w.winfo_children():visit(child)
        visit(window);self.poll()
        window.bind('<Destroy>',self.destroy,add='+')
    def apply(self,dpi,work):
        w=self.window;scale=scala_monitor(dpi,work);w.scale=scale
        style=ttk.Style(w)
        for widget,desc,pixels,name in self.fonts:
            f=(desc['family'],-max(8,round(pixels*scale)),desc['weight'],desc['slant'])
            if name:style.configure(name,font=f);style.configure(name+'.Tab',font=f);style.configure(name+'.Label',font=f);style.configure(name+'.Tab',font=f);style.configure(name+'.Label',font=f)
            else:widget.configure(font=f)
        w.update_idletasks()
        style.configure('Blue.TLabelframe.Label',foreground='#1a4d7a',font=('Segoe UI',-max(9,round(13.333*scale)),'bold'))
        if hasattr(w,'input_pane'):
            common=max(round(150*scale),max(font.Font(root=w,font=e.cget('font')).measure(value) for key,e in w.widgets.items() for value in ([__import__('gui_app').SHORT.get(x,x) for x in __import__('campi').FIELDS[key]['choices']] if __import__('campi').FIELDS[key]['choices'] else ['00000,00']))+round(26*scale))
            label_width=0
            for inner in w.input_inners:
                inner.columnconfigure(1,minsize=common)
                for label in inner.grid_slaves(column=0):
                    if int(label.grid_info().get('columnspan',1))==1:label_width=max(label_width,label.winfo_reqwidth())
            width=label_width+common+max(130,round(130*scale))
            for inner in w.input_inners:
                for label in inner.grid_slaves():
                    try:
                        if int(label.cget('wraplength') or 0)>0:label.configure(wraplength=max(160,width-round(55*scale)))
                    except tk.TclError:pass
            for canvas in w.scroll_canvases[:6]:canvas.configure(width=width-24)
            w.input_pane.sashpos(0,width)
            w.minsize(round(1050*scale),round(650*scale))
            for widget in w.details.values():widget.configure(wraplength=max(230,round(680*scale)))
            w.redraw()
        else:w.minsize(round(700*scale),round(340*scale))
        if self.provider:self.provider.fit(work,scale)
    def poll(self):
        w=self.window
        try:
            data=self.provider.read() if self.provider else (0,96,(0,0,w.winfo_screenwidth(),w.winfo_screenheight()))
            if data and data!=self.last:
                self.last=data;self.apply(data[1],data[2])
            self.job=w.after(400,self.poll)
        except tk.TclError:pass
    def destroy(self,event):
        if event.widget is self.window and self.job:
            try:self.window.after_cancel(self.job)
            except tk.TclError:pass

