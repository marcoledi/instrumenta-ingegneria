"""Controlli numerici separati dai controlli di resistenza del modello."""
import math


def _difference(a, b, keys):
    return max(abs(a[k]-b[k])/max(1.,abs(b[k])) for k in keys)


def solve_verified(p, solver=None, meshes=(240,480,960,1920)):
    if solver is None:
        from equilibrio import solve as solver
    previous=None;history=[]
    for mesh in meshes:
        current=solver(p,slices=mesh)
        finite=all(math.isfinite(current[k]) for k in ('x','z','C','T','eps_c_max','eps_s_max','residual_N','residual_M'))
        equilibrium=finite and abs(current['residual_N'])<=1e-6*max(1.,abs(p['NEd'])) and abs(current['residual_M'])<=1e-6*max(1.,abs(p['MEd']))
        if not equilibrium:
            raise ValueError('NON VALUTABILE: residui o valori non finiti nell’equilibrio N-M')
        error=_difference(previous,current,('x','z','C','T')) if previous else math.inf
        area_stable=previous is not None and abs(previous['A_tension_effective']-current['A_tension_effective'])<=1e-6
        strain_error=max(abs(previous[k]-current[k]) for k in ('eps_c_max','eps_s_max')) if previous else math.inf
        history.append(dict(slices=mesh,relative_change=error if previous else None,strain_change=strain_error if previous else None))
        if len(history)>=3 and error<=.001 and strain_error<=1e-6 and area_stable:
            current.update(converged=True,mesh_error=error,convergence_history=history,
                           checks={'Equilibrio normale':True,'Equilibrio del momento':True,
                                   'Raffinamento integrazione':True,
                                   'Deformazione calcestruzzo':current['eps_c_max']<=p['eps_cu']+1e-8,
                                   'Deformazione acciaio':current['eps_s_max']<=p['eps_su']+1e-8},
                           status='VERIFICA EQUILIBRIO N-M SODDISFATTA')
            if not all(current['checks'].values()):
                raise ValueError('VERIFICA N-M NON SODDISFATTA: limiti di deformazione superati; nessun valore x-z trasferito')
            return current
        previous=current
    raise ValueError('NON VALUTABILE: raffinamento N-M non convergente entro 1920 strisce; nessun risultato trasferito')


def fit_verified(p,e,solver=None,meshes=(160,320,640,1280)):
    if solver is None:
        from sezione_inscritta import calculate as solver
    previous=None;history=[]
    for mesh in meshes:
        current=solver(p,e,depth_steps=mesh)
        # An unsupported physical branch is not a failed numerical convergence.
        if not current.get('available'):
            current.update(converged=False,convergence_history=history)
            return current
        finite=all(math.isfinite(current[k]) for k in ('utilization','capacity','z','bw','Ac_cap','residual_N','residual_M'))
        if not finite:
            raise ValueError('NON VALUTABILE: valori non finiti nella sezione inscritta')
        error=_difference(previous,current,('utilization','capacity','z','bw','Ac_cap')) if previous else math.inf
        stable=previous is not None and previous['checks']==current['checks'] and previous['selected_bars']==current['selected_bars']
        history.append(dict(depth_steps=mesh,relative_change=error if previous else None,status=current['status']))
        if len(history)>=3 and error<=.001 and stable:
            # Also require distance from the decision threshold larger than the
            # last observed absolute change of each utilisation. Never round UR.
            ratios=('tension_ratio','compression_ratio','web_ratio','stirrups_ratio')
            uncertain=any(abs(current[k]-1)<=abs(current[k]-previous[k])+1e-8 for k in ratios)
            if not uncertain:
                current['checks']['Convergenza ricerca sezione']=True
                current.update(converged=True,mesh_error=error,convergence_history=history)
                return current
        previous=current
    raise ValueError('NON VALUTABILE: ricerca sezione inscritta o esito vicino alla soglia non stabilizzato entro 1280 profondità')
