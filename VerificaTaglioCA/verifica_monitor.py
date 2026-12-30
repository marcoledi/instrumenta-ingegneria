"""Controlli di scala, leggibilità input e invariabilità dei risultati."""
from gui_app import ShearCheckApp,abilita_alta_risoluzione
from monitor_dpi import rettangolo_finestra,scala_monitor

def check():
    abilita_alta_risoluzione();a=ShearCheckApp();a.update()
    try:
        adapter=a.monitor_adapter;adapter.stop();adapter.provider=None
        result=a._last_result;inputs=a._read_inputs();selected=a.tree.get_children()[0]
        a.tree.selection_set(selected);a._mostra_formule_selezionate();a.update()
        cases=[(192,(0,0,3840,2100)),(96,(0,0,1920,1040)),(120,(0,0,1920,1020)),(144,(-1366,0,0,728)),(192,(0,0,3840,2100))]
        sizes=[];checks=0
        for dpi,work in cases:
            adapter.apply(dpi,work);a.update()
            assert a._read_inputs()==inputs and a._last_result is result
            assert selected in a.tree.selection()
            assert a.canvas_sezione.find_all() and a.canvas_taglio.find_all()
            assert all(w.cget('image') for w,_ in a._formula_widgets if w.winfo_exists())
            for key,w in a.input_rows.items():
                text=a.input_vars[key].get()
                if not text:continue
                x,y,width,height=w.bbox(len(text)-1)
                assert x>=0 and x+width<=w.winfo_width()-3,(dpi,key,w.bbox(len(text)-1),w.winfo_width())
                assert y>=0 and y+height<=w.winfo_height()-1
                checks+=1
            x,y,w,h=rettangolo_finestra((0,0,2400,1600),work,scala_monitor(dpi,work))
            assert work[0]<=x<x+w<=work[2] and work[1]<=y<y+h<=work[3]
            sizes.append(abs(adapter.font_for(('Segoe UI',10)).cget('size')))
        assert sizes[0]==sizes[-1] and max(sizes)>min(sizes)
        assert len(adapter.fonts)<100
        print('PASS:',checks,'controlli input; 5 transizioni DPI, grafici, formule, selezioni e risultati invariati.')
    finally:a.destroy()

if __name__=='__main__':check()
