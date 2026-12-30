"""Confronti SMCFT con esempi pubblicati e ricostruzione indipendente."""
import math
from mcft_iterativa import solve_panel,calculate,ModelError,_bisect
from calc_engine import calculate as calculate_all


def run():
    # Bentz/Vecchio/Collins 2006, pp.619-620: elastic and crack-yield branches.
    # Published values are rounded, therefore use matching precision.
    a=solve_panel(42.6,450,450,200000,.0296,2/450,0,158)
    assert abs(a['v']-4.23)<.01 and abs(a['theta']-33.6)<.1
    assert abs(a['vc']-1.217)<.005 and abs(a['fsxcr']-277)<1
    assert 'elastico' in a['branch'] and all(a['checks'].values())
    b=solve_panel(31,380,380,200000,.0079,.0079,0,150)
    assert abs(b['v']-3.03)<.01 and abs(b['eps_x']-.00330)<.00001
    assert abs(b['fsxcr']-380)<1e-5
    assert 'Snervamento' in b['branch'] and all(b['checks'].values())
    for q in (a,b):
        cot=1/math.tan(math.radians(q['theta']))
        assert abs(q['fsxcr']-(q['fx']+(q['v']+q['vc'])*cot)/q['rho_x'])<1e-9
        assert abs(q['v']-q['vc']-q['vs'])<1e-9
        assert abs(q['rho_z']*q['fsz']+q['vc']/cot-q['v']/cot)<1e-9
        assert abs(q['rho_x']*q['fsx']+q['vc']/cot-q['v']*cot-q['fx'])<1e-9
    cap=solve_panel(30,450,450,200000,.1,.04,0,300)
    assert cap['v_uncapped']>cap['v_limit'] and cap['v']==7.5
    assert cap['fsz']<450 and all(cap['checks'].values())
    positive=solve_panel(42.6,450,450,200000,.0296,2/450,1.,158)
    assert positive['eps_x']>a['eps_x'] and positive['v']<a['v']
    no=solve_panel(38,450,450,200000,.02,0,0,500)
    assert no['vs']==0 and no['fsz']==0 and all(no['checks'].values())
    for values in [(0,450,450,200000,.02,0,0,300),(38,450,450,200000,0,0,0,300),
                   (38,450,450,200000,1,0,0,300),(38,450,450,200000,.02,0,math.nan,300),
                   (38,450,450,200000,.02,0,10,300)]:
        try:solve_panel(*values)
        except ModelError:pass
        else:raise AssertionError(values)
    try:_bisect(lambda x:x-.123,0,1,1e-20,max_iterations=1)
    except ModelError:pass
    else:raise AssertionError('Arresto iterativo assente')
    r=calculate_all(dict(costruzione='Esistente',metodo_z='Equilibrio N-M'))
    m=r['mcft'];p=r['inputs']
    assert m['available'] and m['converged'] and m['status']=='VERIFICA SODDISFATTA'
    assert math.isclose(m['capacity'],m['v']*r['geometry']['bw']*r['geometry']['z']/1000)
    assert math.isclose(m['rho_x'],r['values']['s0_B41']/m['area'])
    assert m['fx']==0 and r['values']['s3_B7']==m['eps_x']
    boundary=calculate(dict(p,VEd=m['capacity']),r['geometry'],r['values']['s0_B41'])
    assert not boundary['available'] and 'soglia' in boundary['status']
    assert r['values']['s3_B33']==m['status'] and 'DA VERIFICARE' not in r['values']['s3_B34']
    assert next(x for x in r['summary'] if x['name']=='SMCFT iterativa')['status']==m['status']
    # Demand affects the verdict, not the independently assigned fx capacity.
    fail=calculate_all(dict(p,metodo_z='Manuale',zman=p['zman'],VEd=1000))['mcft']
    assert fail['status']=='VERIFICA NON SODDISFATTA' and not fail['checks']['Domanda di taglio']
    auto=calculate_all()['mcft'];assert auto['status']=='DA COMPLETARE: z DA EQUILIBRIO'
    # External old strain input is obsolete and cannot govern the new iteration.
    other=calculate_all(dict(p,eps_x=.01))['mcft']
    assert other['eps_x']==m['eps_x'] and other['capacity']==m['capacity']
    no=calculate_all(dict(p,metodo_z='Manuale',zman=300,tipo='Assente',fcm=80))['mcft']
    assert no['ag']==0 and no['sxe']==35*p['sx']/16
    from gui_app import TaglioCircolareApp
    app=TaglioCircolareApp('Esistente')
    try:
        assert 'eps_x' not in app.entries
        for key in ('fx_mcft','Asx_mcft','eps_mcft_max'):assert key in app.entries
        app.vars['metodo_z'].set('Equilibrio N-M');assert app.recalculate();app.update()
        tree=app.trees['Taglio Letteratura']
        assert tree.exists('mcft_residual') and tree.exists('mcft_fsxcr')
        app.vars['fx_mcft'].set('1');assert app.recalculate()
        assert app.result['mcft']['fx']==1
        app.vars['fx_mcft'].set('-100');assert app.recalculate()
        assert not app.result['mcft']['available']
        assert 'NON VALUTABILE' in tree.set('s3_B33','status')
        assert tree.set('s3_B33','value')==''
        assert not tree.exists('mcft_residual')
    finally:app.destroy()
    return True


if __name__=='__main__':print(run())
