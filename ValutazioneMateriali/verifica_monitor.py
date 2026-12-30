"""Simulazioni ripetibili dei cambi DPI/risoluzione e lettura monitor Windows."""
from adattamento_monitor import scala_monitor,rettangolo_finestra
from gui_materiali import App
import math

def run():
    cases=[(192,(0,0,3840,2100)),(96,(3840,0,5760,1040)),
           (144,(-1366,0,0,728)),(96,(0,-768,1366,-40))]
    for dpi,work in cases:
        scale=scala_monitor(dpi,work)
        x,y,w,h=rettangolo_finestra((0,0,2500,1800),work,scale)
        assert work[0]<=x<x+w<=work[2] and work[1]<=y<y+h<=work[3]
    assert scala_monitor(192,cases[0][1])>scala_monitor(96,cases[1][1])
    app=App();app.update()
    try:
        adapter=app.monitor_adapter;adapter.stop();adapter.provider=None
        app.ctipo.set('Cubi da getto');app.switch_cls();app.cg.add()
        g=app.cg;row=g.t.get_children()[0]
        g.t.set(row,'L','150');g.t.set(row,'Rc','30');app.recalc()
        g.select_cell(row,3);g.edit();g.editor.delete(0,'end');g.editor.insert(0,'35')
        widths=[c[2] for c in g.columns];g.user_widths=list(widths)
        initial=adapter.scale;previous_font=None;sizes=[]
        for dpi,work in cases+cases[::-1]:
            adapter.apply(dpi,work);app.update()
            assert app.cr['mean']==35 and g.t.set(row,'Rc')=='35'
            assert g.active==(row,3) and row in g.t.selection()
            assert all(g.canvas.itemcget(g.cells[row,c][0],'fill')=='#dbeaf7' for c in range(len(g.columns)))
            assert g.rowheight==g.cellfont.metrics('linespace')+max(3,round(6*adapter.scale))
            assert app.cc[0].find_all()
            sizes.append(abs(g.cellfont.cget('size')))
        assert max(sizes)>min(sizes)
        # Returning to the same scale does not accumulate zoom.
        adapter.apply(192,cases[0][1]);a=(g.rowheight,list(g.user_widths))
        adapter.apply(192,cases[0][1]);assert a==(g.rowheight,g.user_widths)
        assert len(adapter.fonts)<100
        print('OK: 8 passaggi simulati, DPI 96/144/192, schermi piccoli, coordinate negative, dati/selezioni e zoom senza accumulo.')
    finally:app.destroy()

if __name__=='__main__':run()
