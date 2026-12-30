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

