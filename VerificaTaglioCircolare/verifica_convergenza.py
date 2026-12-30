"""Regressioni degli esiti e arresti controllati del raffinamento numerico."""
import math
from copy import deepcopy
from campi import DEFAULT_INPUTS
from calc_engine import calculate,InputError
from convergenza import solve_verified,fit_verified
from equilibrio import solve


def run():
    p=dict(DEFAULT_INPUTS,metodo_z='Equilibrio N-M')
    r=calculate(p);e=r['equilibrium'];s=r['inscribed']
    assert e['converged'] and s['converged']
    assert len(e['convergence_history'])>=3 and len(s['convergence_history'])>=3
    assert e['mesh_error']<=.001 and s['mesh_error']<=.001
    assert all(e['checks'].values()) and all(s['checks'].values())
    assert r['values']['s1_B17']=='VERIFICA SODDISFATTA'
    assert 'PRELIMINARE' not in r['values']['s1_B30']
    assert 'PRELIMINARE' not in r['values']['s2_B36']
    assert 'PRELIMINARE' not in r['values']['s2_B43']
    assert 'DA COMPLETARE' in r['values']['s1_B10']
    for V in (200,250):
        f=calculate(dict(p,VEd=V))
        assert f['inscribed']['converged']
        assert f['values']['s1_B17']=='VERIFICA NON SODDISFATTA'
    for changes in (dict(MEd=-100),dict(n_l=19),dict(costruzione='Esistente'),dict(tipo='Spirale',s=150)):
        case=calculate(dict(p,**changes))
        assert case['equilibrium']['converged'] and case['inscribed']['converged']
    short=calculate(dict(p,costruzione='Esistente',Ls=800,VR_ec2_2004=200))
    assert short['ec8']['status'] in ('VERIFICA SODDISFATTA','VERIFICA NON SODDISFATTA')
    secondary_p=dict(short['inputs'],classe_el='Secondario')
    secondary=calculate(secondary_p)
    independent=solve_verified(dict(secondary_p,gamma_c=1.,gamma_s=1.))
    assert secondary['ec8']['z_used']==independent['z']
    assert secondary['ec8']['x_used']==independent['x']
    assert not math.isclose(secondary['geometry']['z'],independent['z'],rel_tol=1e-4)
    assert secondary['ec8']['nm_slices']>=960
    assert 'DA COMPLETARE' in r['ec8']['status']
    automatic=calculate()
    assert 'PRELIMINARE' in automatic['values']['s1_B17']
    assert 'PRELIMINARE' in calculate(dict(p,metodo_z='Automatico 0,9d',Ls=800,VR_ec2_2004=200))['ec8']['status']
    assert 'NON VALIDATA' not in r['values']['s3_B33']
    assert r['mcft']['converged']
    for changes in (dict(tipo='Assente'),dict(VEd=10)):
        case=calculate(dict(p,**changes))
        assert not case['inscribed']['available']
        assert case['values']['s1_B17']!='VERIFICA SODDISFATTA'
    # Inject numerical faults independently from the actual solvers.
    def bad_residual(p,slices):
        t=deepcopy(e);t['residual_N']=1.;return t
    def nonfinite(p,slices):
        t=deepcopy(e);t['z']=math.nan;return t
    def oscillating(p,slices):
        t=deepcopy(e);t['x']*=1.01 if slices in (240,960) else .99;return t
    for solver in (bad_residual,nonfinite,oscillating):
        try:solve_verified(p,solver=solver)
        except ValueError as exc:assert 'NON VALUTABILE' in str(exc)
        else:raise AssertionError('Errore numerico non intercettato')
    def changing_fit(p,e,depth_steps):
        t=deepcopy(s);t['capacity']*=1.1 if depth_steps in (160,640) else .9;return t
    def threshold_fit(p,e,depth_steps):
        t=deepcopy(s);t['tension_ratio']=1.;return t
    for solver in (changing_fit,threshold_fit):
        try:fit_verified(p,e,solver=solver)
        except ValueError as exc:assert 'NON VALUTABILE' in str(exc)
        else:raise AssertionError('Ricerca instabile accettata')
    # A check exceeding its material limit must never transfer x and z.
    def overstrain(p,slices):
        t=deepcopy(e);t['eps_c_max']=p['eps_cu']+.001;return t
    try:solve_verified(p,solver=overstrain)
    except ValueError as exc:assert 'NON SODDISFATTA' in str(exc)
    else:raise AssertionError('Limite di deformazione ignorato')
    # The refined response agrees with a separately computed denser integration.
    fine=solve(p,3840)
    for key in ('x','z','C','T'):
        assert abs(e[key]-fine[key])/max(1.,abs(fine[key]))<.001
    return True


if __name__=='__main__':print(run())
