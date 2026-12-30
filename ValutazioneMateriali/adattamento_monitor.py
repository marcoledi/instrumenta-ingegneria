"""Adattamento per monitor: DPI Windows, area di lavoro e font espliciti.

Il controllo periodico evita di sostituire la window procedure gestita da Tk.
"""
import sys
import math
import tkinter as tk
from tkinter import font as tkfont,ttk

def scala_monitor(dpi,work):
    """Contiene il layout anche su monitor con pochi pixel e DPI elevati."""
    left,top,right,bottom=work
    return max(.65,min(3.,dpi/96.,(right-left)/1280.,(bottom-top)/900.))

def rettangolo_finestra(rect,work,scale):
    left,top,right,bottom=work;margin=8
    width=min(max(1,right-left-2*margin),max(rect[2]-rect[0],round(1100*scale)))
    height=min(max(1,bottom-top-2*margin),max(rect[3]-rect[1],round(760*scale)))
    return (max(left+margin,min(rect[0],right-margin-width)),
            max(top+margin,min(rect[1],bottom-margin-height)),width,height)

class MonitorWindows:
    def __init__(self,root):
        import ctypes as c
        from ctypes import wintypes as w
        self.c=c;self.root=root;self.u=c.WinDLL('user32',use_last_error=True)
        self.u.GetAncestor.argtypes=[w.HWND,w.UINT];self.u.GetAncestor.restype=w.HWND
        self.u.MonitorFromWindow.argtypes=[w.HWND,w.DWORD];self.u.MonitorFromWindow.restype=w.HMONITOR
        class INFO(c.Structure):
            _fields_=[('cbSize',w.DWORD),('rcMonitor',w.RECT),('rcWork',w.RECT),('dwFlags',w.DWORD)]
        self.INFO=INFO
        self.u.GetMonitorInfoW.argtypes=[w.HMONITOR,c.POINTER(INFO)];self.u.GetMonitorInfoW.restype=w.BOOL
        self.u.GetWindowRect.argtypes=[w.HWND,c.POINTER(w.RECT)];self.u.GetWindowRect.restype=w.BOOL
        self.u.SetWindowPos.argtypes=[w.HWND,w.HWND,c.c_int,c.c_int,c.c_int,c.c_int,w.UINT];self.u.SetWindowPos.restype=w.BOOL
        self.u.IsIconic.argtypes=[w.HWND];self.u.IsIconic.restype=w.BOOL
        self.u.IsZoomed.argtypes=[w.HWND];self.u.IsZoomed.restype=w.BOOL
        self.u.GetDpiForWindow.argtypes=[w.HWND];self.u.GetDpiForWindow.restype=w.UINT
        self.RECT=w.RECT
    def hwnd(self):return self.u.GetAncestor(self.root.winfo_id(),2) or self.root.winfo_id()
    def read(self):
        hwnd=self.hwnd()
        if self.u.IsIconic(hwnd):return None
        monitor=self.u.MonitorFromWindow(hwnd,2);info=self.INFO();info.cbSize=self.c.sizeof(info)
        if not self.u.GetMonitorInfoW(monitor,self.c.byref(info)):return None
        r=info.rcWork
        return (monitor,self.u.GetDpiForWindow(hwnd) or 96,(r.left,r.top,r.right,r.bottom))
    def fit(self,work,scale):
        hwnd=self.hwnd()
        if self.u.IsIconic(hwnd) or self.u.IsZoomed(hwnd):return
        rect=self.RECT()
        if not self.u.GetWindowRect(hwnd,self.c.byref(rect)):return
        x,y,width,height=rettangolo_finestra((rect.left,rect.top,rect.right,rect.bottom),work,scale)
        # Native coordinates support monitors to the left/above the primary screen.
        self.u.SetWindowPos(hwnd,None,x,y,width,height,0x0014) # no Z-order change, no activation

class AdattamentoMonitor:
    def __init__(self,root,provider=None):
        self.root=root;self.scale=1.;self.fonts={};self.wraps=[];self.logo_widgets=[];self.signature=None;self.after_id=None
        try:self.provider=provider or (MonitorWindows(root) if sys.platform=='win32' else None)
        except (AttributeError,OSError):self.provider=None
        self._capture_widgets(root)
        for name in ('TkDefaultFont','TkTextFont','TkMenuFont','TkHeadingFont','TkTooltipFont','TkFixedFont'):
            try:
                f=tkfont.nametofont(name,root=root);self.fonts[('named',name)]=(f,abs(f.cget('size')))
            except tk.TclError:pass
        for sheet in (root.carote,root.cubi,root.sg):
            for f in (sheet.cellfont,sheet.boldfont):self.fonts[('named',str(f))]=(f,abs(f.cget('size')))
        root.ui_font=self.font_for
        root.bind('<Destroy>',lambda e:self.stop() if e.widget is root else None,add='+')
        self.poll()
    def _capture_widgets(self,widget):
        try:
            spec=widget.cget('font')
            if spec:widget.configure(font=self.font_for(spec))
        except tk.TclError:pass
        try:
            wrap=int(str(widget.cget('wraplength')))
            if wrap:self.wraps.append((widget,wrap))
        except (tk.TclError,ValueError):pass
        try:
            if str(widget.cget('image'))==str(self.root.logo):self.logo_widgets.append(widget)
        except tk.TclError:pass
        for child in widget.winfo_children():self._capture_widgets(child)
    def font_for(self,spec):
        key=('spec',str(spec))
        if key not in self.fonts:
            f=tkfont.Font(root=self.root,font=spec);size=f.cget('size')
            points=size if size>0 else abs(size)*72/96
            self.fonts[key]=(f,points);f.configure(size=-max(1,round(points*96/72*self.scale)))
        return self.fonts[key][0]
    def apply(self,dpi,work):
        scale=scala_monitor(dpi,work);old=self.scale
        # Commit before moving the editing overlay; data and selections are retained.
        self.root.commit_sheets();self.scale=scale
        self.root.tk.call('tk','scaling',scale*96/72)
        for f,points in self.fonts.values():f.configure(size=-max(1,round(points*96/72*scale)))
        for widget,wrap in self.wraps:widget.configure(wraplength=round(wrap*scale))
        if self.logo_widgets:
            from gui_materiali import rp
            source=tk.PhotoImage(master=self.root,file=rp('assets/logo64.png'))
            target=max(16,round(32*scale));divisor=math.gcd(target,64)
            self.logo_display=source.zoom(target//divisor).subsample(64//divisor)
            for widget in self.logo_widgets:widget.configure(image=self.logo_display)
        style=ttk.Style(self.root)
        style.configure('.',font=self.font_for(('Segoe UI',10)))
        style.configure('TLabelframe.Label',font=self.font_for(('Segoe UI',10,'bold')))
        style.configure('Grid.Treeview',font=self.font_for(('Segoe UI',10)))
        style.configure('Grid.Treeview.Heading',font=self.font_for(('Segoe UI',10,'bold')))
        style.configure('TScrollbar',arrowsize=max(10,round(15*scale)))
        for sheet in (self.root.carote,self.root.cubi,self.root.sg):
            if sheet.user_widths is not None:sheet.user_widths=[max(42,round(w*scale/old)) for w in sheet.user_widths]
            sheet.display_scale=scale
            sheet.rowheight=sheet.cellfont.metrics('linespace')+max(3,round(6*scale))
            sheet.head.configure(height=sheet.rowheight+round(8*scale));sheet.canvas.configure(yscrollincrement=sheet.rowheight)
            sheet.paint()
        self.root.ui_scale=scale
        self.root.update_idletasks()
        if self.provider:self.provider.fit(work,scale)
        self.root.draw()
    def poll(self):
        if not self.root.winfo_exists():return
        try:
            info=self.provider.read() if self.provider else (0,96,(0,0,self.root.winfo_screenwidth(),self.root.winfo_screenheight()))
            if info and info!=self.signature:
                self.signature=info;self.apply(info[1],info[2])
        except (tk.TclError,OSError):pass
        self.after_id=self.root.after(300,self.poll)
    def stop(self):
        if self.after_id:
            self.root.after_cancel(self.after_id);self.after_id=None
