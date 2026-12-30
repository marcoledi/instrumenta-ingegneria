"""Controlli della grafica, dei bordi, dello zoom e dell'adattamento DPI."""
import math
from types import SimpleNamespace
from gui_app import PunzonamentoApp,abilita_alta_risoluzione
from calc_engine import calculate,DEFAULT_INPUTS
import schema

def check():
    count=0
    for kind in ('Soletta','Platea'):
        for pos in ('Interno','Bordo','Angolo'):
            for shape in ('Quadrato','Rettangolare','Circolare'):
                v=dict(DEFAULT_INPUTS,tipo_elemento=kind,pos_supp=pos,tipo_sez=shape,b0_manuale=900,b05_lordo_manuale=1600)
                r=calculate(v);g=schema.geometria_pianta(r);xmin,ymin=schema.bordi_liberi(r)
                for f in g['file']:
                    assert all(schema.punto_interno(p,r) for p in f['punti'])
                for poly in (g['perimetro_b05'],g['perimetro_out']):
                    if poly is None:continue
                    segs=schema.segmenti_interni(poly,r);assert segs
                    for a,b in segs:
                        for x,y in (a,b):
                            assert xmin is None or x>=xmin-1e-7
                            assert ymin is None or y>=ymin-1e-7
                    if pos!='Interno':assert sum(math.dist(a,b) for a,b in segs)<sum(math.dist(a,b) for a,b in zip(poly,poly[1:]+poly[:1]))
                section=schema.geometria_sezione(r)
                assert all(section['soletta'][0]<=x<=section['soletta'][2] for x,_,_ in section['barre'])
                assert section['pilastro'][3]<=0 if kind=='Soletta' else section['pilastro'][1]>=r['h']
                count+=1
    abilita_alta_risoluzione();app=PunzonamentoApp();app.update()
    app.notebook.select(app.canvas_pianta.master.master);app.update()  # gli schemi si disegnano sulla scheda SCHEMA
    try:
        adapter=app.monitor_adapter;adapter.stop();adapter.provider=None
        for kind in ('Soletta','Platea'):
            for pos in ('Interno','Bordo','Angolo'):
                for reinforcement,tag in [('Pioli','piolo'),('Staffe chiuse','staffa'),('Spilli singoli','spillo')]:
                    for layout in ('Radiale','Ortogonale'):
                        v=dict(DEFAULT_INPUTS,tipo_elemento=kind,pos_supp=pos,tipo_w=reinforcement,disp_w=layout,b0_manuale=900,b05_lordo_manuale=1600)
                        app._carica_valori(v);app.update();assert app._last_result
                        assert app.canvas_pianta.find_withtag(tag) and app.canvas_sezione.find_withtag(tag)
                        assert bool(app.canvas_pianta.find_withtag('bordo_libero'))==(pos!='Interno')
                        assert len(app.canvas_pianta.find_withtag('bordo_libero'))==(2 if pos=='Angolo' else 1 if pos=='Bordo' else 0)
        before=app._last_result.copy();old=app.canvas_pianta.bbox('plan_geom')
        app._zoom_pianta(2);new=app.canvas_pianta.bbox('plan_geom');assert new[2]-new[0]>1.8*(old[2]-old[0])
        assert app._last_result==before and app.zoom_var.get()=='200%'
        app._pan_begin(SimpleNamespace(x=50,y=50));app._pan_move(SimpleNamespace(x=100,y=80));assert app._plan_pan==(50.,30.)
        app._reset_pianta();assert app._plan_zoom==1 and app._plan_pan==(0.,0.)
        for _ in range(15):app._zoom_pianta(2)
        assert app._plan_zoom==6
        app._reset_pianta()
        for store in (app.val_base,app.val_senza,app.val_con,app.val_dett):
            labels=[label for label,_ in store.values()]
            for a,b in zip(labels,labels[1:]):assert a.cget('style')!=b.cget('style')
        def labels(widget):
            out=[]
            for child in widget.winfo_children():
                try:out.append(str(child.cget('text')))
                except Exception:pass
                out+=labels(child)
            return out
        for tab in app.notebook.tabs()[2:]:
            assert not any('UNI EN' in text for text in labels(app.nametowidget(tab)))
        inputs=app._read_inputs();sizes=[]
        for dpi,work in [(192,(0,0,3840,2100)),(96,(0,0,1920,1040)),(144,(-1366,0,0,728)),(192,(0,0,3840,2100))]:
            adapter.apply(dpi,work);app.update();assert app._read_inputs()==inputs and app._last_result==before
            sizes.append(abs(adapter.font_for(('Segoe UI',10)).cget('size')))
        assert sizes[0]==sizes[-1] and max(sizes)>min(sizes)
        print('PASS:',count,'casi geometrici, 36 viste armature/disposizioni, zoom, trascinamento, righe alternate, riferimenti rimossi e DPI.')
    finally:app.destroy()

if __name__=='__main__':check()
