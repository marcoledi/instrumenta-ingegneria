"""Sezioni cave, compatibilità dei progetti e adattamento dell'interfaccia."""
import math
from calc_engine import calculate,InputError
from campi import DEFAULTS
from verifica_programma import verify

def check():
    checks=verify()
    v=dict(DEFAULTS,tipo_sezione='Cava',b=1200,h=1000,c=40,t_top=120,t_bottom=160,t_left=140,t_right=180)
    r=calculate(v)
    assert r['b_inner']==880 and r['h_inner']==720
    assert r['Ac']==1200000-880*720 and r['bm']==1040 and r['hm']==860
    assert r['A']==1040*860 and r['um']==3800 and r['t']==120
    expected=2*r['A']*120*r['fcd_red']*r['cot']/(1+r['cot']**2)/1e6
    assert math.isclose(r['TRcd'],expected)
    for wall in ('t_top','t_bottom','t_left','t_right'):
        local=2*r['A']*v[wall]*r['fcd_red']*r['cot']/(1+r['cot']**2)/1e6
        assert r['TRcd']<=local+1e-9
    uniform=calculate(dict(v,t_top=150,t_bottom=150,t_left=150,t_right=150))
    assert uniform['A']==1050*850 and uniform['um']==3800 and uniform['t']==150
    rotated=calculate(dict(v,b=v['h'],h=v['b'],t_left=v['t_top'],t_right=v['t_bottom'],t_top=v['t_left'],t_bottom=v['t_right']))
    for key in ('Ac','A','um','t','TRcd','TRsd','TRld','TRd'):assert math.isclose(rotated[key],r[key])
    assert r['avvisi']==[]
    # TOR-D1: parete < 2c accettata con avviso, t = spessore minimo reale (non portato a 2c)
    thin=calculate(dict(v,t_left=70))
    assert thin['t']==70 and len(thin['avvisi'])==1 and 't_left' in thin['avvisi'][0]
    assert math.isclose(thin['TRcd'],2*thin['A']*70*thin['fcd_red']*thin['cot']/(1+thin['cot']**2)/1e6)
    assert len(calculate(dict(v,t_left=70,t_top=60))['avvisi'])==2
    assert calculate(dict(v,t_left=80))['avvisi']==[]
    for kwargs in [dict(t_left=48),dict(t_top=0),dict(t_left=700,t_right=500),dict(t_top=500,t_bottom=500),dict(t_left=float('nan')),dict(tipo_sezione='Aperta')]:
        try:calculate(dict(v,**kwargs))
        except InputError:pass
        else:raise AssertionError(kwargs)
    from gui_app import App,enable_dpi
    enable_dpi();a=App();a.update()
    try:
        assert a.res is not None
        assert all(str(a.input_widgets[k].cget('state'))=='disabled' for k in ('t_top','t_bottom','t_left','t_right'))
        tabs=[a.nb.tab(x,'text') for x in a.nb.tabs()];assert 'Esito' not in tabs and tabs[0]=='Schema' and len(a.esito.righe)==5 and len(a.esito_int.righe)==1
        a.set_values(dict(v,t_left=70));a.update();assert a.esito.righe[-1]['stato']=='AVVISO'
        a.nb.select(0);a.set_values(v);a.update();assert a.res['input']['tipo_sezione']=='Cava' and len(a.esito.righe)==5
        assert all(cv.find_withtag('foro') for cv in a.canvases)
        before=a.values();result=a.res
        adapter=a.monitor_adapter;adapter.stop();adapter.provider=None;sizes=[];bounds=0
        for dpi,work in [(192,(0,0,3840,2100)),(96,(0,0,1920,1040)),(144,(-1366,0,0,728)),(192,(0,0,3840,2100))]:
            adapter.apply(dpi,work);a.update();assert a.values()==before and a.res is result
            for k,w in a.input_widgets.items():
                if w.winfo_class() not in ('Entry','TEntry'):continue
                from tkinter import font
                text=a.vars[k].get();f=font.Font(font=w.cget('font'))
                assert f.measure(text)+4<=w.winfo_width(),(dpi,k,w.winfo_width())
                assert f.metrics('linespace')+4<=w.winfo_height(),(dpi,k,w.winfo_height())
                bounds+=1
            sizes.append(abs(adapter.font_for(('Segoe UI',10)).cget('size')))
        assert sizes[0]==sizes[-1] and max(sizes)>min(sizes)
        a.vars['t_left'].set('1100');assert not a.recalc(False) and a.res is None
        old={k:v for k,v in DEFAULTS.items() if k not in ('tipo_sezione','t_top','t_bottom','t_left','t_right')}
        a.set_values(old);assert a.res and a.res['input']['tipo_sezione']=='Piena'
        print('PASS:',checks,'confronti precedenti; sezioni cave asimmetriche, rotazione, input invalidi, vecchi progetti e',bounds,'controlli testo/DPI.')
    finally:a.destroy()

if __name__=='__main__':check()
