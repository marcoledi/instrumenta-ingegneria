"""Controlla il margine delle cifre nelle celle alle diverse scale DPI."""
from gui_app import PunzonamentoApp,abilita_alta_risoluzione

def check():
    abilita_alta_risoluzione();a=PunzonamentoApp();a.update()
    try:
        adapter=a.monitor_adapter;adapter.stop();adapter.provider=None;checks=0
        for dpi,work in [(96,(0,0,1920,1040)),(120,(0,0,1920,1020)),(144,(0,0,2560,1400)),(192,(0,0,3840,2100)),(144,(0,0,1366,728))]:
            adapter.apply(dpi,work);a.update()
            for key,(_,w,_) in a.input_rows.items():
                if w.winfo_class() not in ('TEntry','Entry') or not w.winfo_ismapped():continue
                text=a.input_vars[key].get()
                if not text:continue
                x,y,width,height=w.bbox(len(text)-1)
                assert x>=0 and x+width<=w.winfo_width()-3,(dpi,key,text,w.bbox(len(text)-1),w.winfo_width())
                assert y>=0 and y+height<=w.winfo_height()-1,(dpi,key,w.bbox(0),w.winfo_height())
                checks+=1
        assert checks>50
        print('PASS:',checks,'controlli di cifre entro i bordi, su 5 configurazioni DPI/area di lavoro.')
    finally:a.destroy()

if __name__=='__main__':check()
