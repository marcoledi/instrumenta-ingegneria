"""Regressione del disallineamento visivo cursore/testo e selezione."""
import ctypes,time
from ctypes import wintypes
from tkinter import font
from gui_app import App,enable_dpi
class GUIInfo(ctypes.Structure):
 _fields_=[('cbSize',wintypes.DWORD),('flags',wintypes.DWORD)]+[(n,wintypes.HWND) for n in ('active','focus','capture','menu','move','caret')]+[('rect',wintypes.RECT)]
def caret_x(app,entry,index):
 entry.icursor(index)
 for _ in range(3):app.update();time.sleep(.02)
 g=GUIInfo();g.cbSize=ctypes.sizeof(g)
 assert ctypes.windll.user32.GetGUIThreadInfo(ctypes.windll.kernel32.GetCurrentThreadId(),ctypes.byref(g))
 return g.rect.left

def check():
 enable_dpi();a=App();a.update();adapter=a.monitor_adapter;adapter.stop();adapter.provider=None
 e=a.input_widgets['VRcd'];e.delete(0,'end');e.insert(0,'200');e.focus_force();a.update()
 try:
  for dpi in (96,120,144,192):
   adapter.apply(dpi,(0,0,3840,2160));a.update();e.focus_force();a.update()
   origin=caret_x(a,e,0);f=font.Font(font=e.cget('font'))
   for index in (1,2,3):
    delta=caret_x(a,e,index)-origin
    assert abs(delta-f.measure(e.get()[:index]))<=1,(dpi,index,delta,f.measure(e.get()[:index]))
   x=e.winfo_width()-5;y=e.winfo_height()//2
   e.event_generate('<ButtonPress-1>',x=x,y=y);e.event_generate('<ButtonRelease-1>',x=x,y=y);a.update();assert e.index('insert')==3
   # Trascinamento: nessun handler deve annullare la selezione al rilascio.
   time.sleep(.55)
   e.event_generate('<ButtonPress-1>',x=x,y=y);e.event_generate('<B1-Motion>',x=0,y=y);e.event_generate('<ButtonRelease-1>',x=0,y=y);a.update()
   assert e.selection_present() and e.index('sel.first')==0 and e.index('sel.last')==3
   e.selection_clear();e.icursor('end');e.event_generate('<Shift-KeyPress-Home>');a.update();assert e.selection_present()
   e.selection_clear();e.icursor('end');e.event_generate('<KeyPress-Left>');a.update();assert e.index('insert')==2
   print('PASS DPI',dpi,': posizione visiva cursore, clic, selezione mouse/tastiera, freccia')
 finally:a.destroy()
if __name__=='__main__':check()
