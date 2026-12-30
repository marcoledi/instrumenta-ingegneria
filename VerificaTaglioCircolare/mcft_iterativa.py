"""SMCFT iterativa, Occhiuzzi §2.5 / Bentz, Vecchio e Collins (2006).

Pannello con fz=0 e fx assegnata, positiva a trazione. Proprietà medie.
Questo è il procedimento semplificato completo, non il sistema MCFT a 15
equazioni né una verifica normativa dell'intero elemento circolare.
"""
import math


class ModelError(ValueError):pass


def _bisect(function,lo,hi,tolerance,max_iterations=100):
    flo=function(lo);fhi=function(hi)
    if not all(math.isfinite(v) for v in (flo,fhi)) or flo*fhi>0:
        raise ModelError('NON VALUTABILE: radice MCFT non racchiusa nel campo delle deformazioni')
    history=[]
    for i in range(max_iterations):
        mid=(lo+hi)/2;fm=function(mid)
        if not math.isfinite(fm):raise ModelError('NON VALUTABILE: residuo MCFT non finito')
        history.append(dict(iteration=i+1,epsilon=mid,residual=fm))
        if abs(fm)<=tolerance:return mid,history
        if flo*fm<=0:hi=mid
        else:lo=mid;flo=fm
    raise ModelError('NON VALUTABILE: MCFT non convergente entro 100 iterazioni')


def solve_panel(fc,fyx,fyz,Es,rho_x,rho_z,fx,sxe,eps_max=.01,tolerance=1e-8):
    if not all(math.isfinite(x) for x in (fc,fyx,fyz,Es,rho_x,rho_z,fx,sxe,eps_max)):
        raise ModelError('NON VALUTABILE: dati MCFT non finiti')
    if min(fc,fyx,fyz,Es,rho_x,sxe,eps_max)<=0 or rho_z<0:
        raise ModelError('NON VALUTABILE: materiali, area longitudinale o geometria MCFT non ammissibili')
    if rho_x>=1 or rho_z>=1:
        raise ModelError('NON VALUTABILE: rapporto di armatura del pannello non inferiore a uno')
    ey=fyx/Es
    if eps_max<=ey:raise ModelError('NON VALUTABILE: limite εx MCFT non maggiore di fyx/Es')
    if fx>=rho_x*fyx:
        raise ModelError('VERIFICA NON SODDISFATTA: fx raggiunge o supera ρx fyx; nessuna riserva a taglio')
    def state(eps):
        beta=.4/(1+1500*eps)*1300/(1000+sxe)
        theta=min(75.,(29+7000*eps)*(.88+sxe/2500))
        cot=1/math.tan(math.radians(theta))
        vc=beta*math.sqrt(fc);vs_y=rho_z*fyz*cot
        # At the compressive-field limit the stirrups need not yield. Reduce
        # their mobilised stress instead of adding vc+vs above 0.25 fc.
        v=min(vc+vs_y,.25*fc);vs=v-vc
        if vs < -1e-10:raise ModelError('NON VALUTABILE: contributo cls oltre il limite del modello')
        f1=vc/cot;fsx=(fx+v*cot-f1)/rho_x
        fsxcr=(fx+(v+vc)*cot)/rho_x
        fsz=vs/(rho_z*cot) if rho_z else 0.
        return dict(eps_x=eps,beta=beta,theta=theta,cot=cot,vc=vc,vs=vs,v=v,v_uncapped=vc+vs_y,
                    v_limit=.25*fc,f1=f1,fsx=fsx,fsxcr=fsxcr,fsz=fsz,
                    f2=v*(cot+1/cot)-f1)
    def elastic(eps):
        q=state(eps)
        return rho_x*Es*eps-fx-q['v']*q['cot']+q['vc']/q['cot']
    def yielding(eps):return (state(eps)['fsxcr']-fyx)*rho_x
    elastic_history=[]
    if elastic(0)>tolerance:
        raise ModelError('NON VALUTABILE: εx richiesta negativa; campo compresso longitudinale non trattato dal procedimento adottato')
    if elastic(ey)>=0:
        eps,elastic_history=_bisect(elastic,0,ey,tolerance)
        q=state(eps)
    else:q=None
    if q is not None and q['fsxcr']<=fyx+1e-6:
        branch='Acciaio longitudinale elastico';history=elastic_history;residual=elastic(eps)
    else:
        # §2.5: once the longitudinal reinforcement yields at the cracks,
        # equations (1)+(11) are no longer the governing elastic closure.
        if yielding(ey)<-tolerance:
            raise ModelError('NON VALUTABILE: transizione alle fessure fuori dal ramo εx ≥ fyx/Es del §2.5')
        eps,history=_bisect(yielding,ey,eps_max,tolerance)
        q=state(eps);branch='Snervamento longitudinale alle fessure';residual=yielding(eps)
    tight=1e-6
    checks={'Convergenza εx':abs(residual)<=tolerance,
            'Barre longitudinali alle fessure':abs(q['fsxcr'])<=fyx+tight,
            'Tensione media longitudinale':abs(q['fsx'])<=fyx+tight,
            'Armatura trasversale mobilitata':abs(q['fsz'])<=fyz+tight,
            'Campo compresso v ≤ 0,25 fc':q['v']<=.25*fc+tight,
            'Equilibrio trasversale medio':abs(rho_z*q['fsz']+q['f1']-q['v']/q['cot'])<=tolerance*10,
            'Equilibrio longitudinale medio':abs(rho_x*q['fsx']+q['f1']-q['v']*q['cot']-fx)<=tolerance*10,
            'Equilibrio alle fessure':abs(rho_x*q['fsxcr']-fx-(q['v']+q['vc'])*q['cot'])<=tolerance*10,
            'Intervallo εx del procedimento':0<=eps<=eps_max,
            'Intervallo inclinazione':0<q['theta']<=75}
    if branch=='Acciaio longitudinale elastico':
        checks['Compatibilità elastica longitudinale']=abs(q['fsx']-Es*eps)<=tolerance/rho_x*2
    q.update(branch=branch,iterations=len(history)+len(elastic_history) if history is not elastic_history else len(history),
             residual=residual,history=history,elastic_history=elastic_history,checks=checks,
             converged=abs(residual)<=tolerance,fc=fc,fyx=fyx,fyz=fyz,rho_x=rho_x,rho_z=rho_z,fx=fx,sxe=sxe,Es=Es)
    return q


def calculate(p,geometry,As_effective):
    area=geometry['bw']*geometry['z'];Asx=p['Asx_mcft'] if p['Asx_mcft']>0 else As_effective
    rho_x=Asx/area if area>0 else 0.
    Asz=0. if p['tipo']=='Assente' else math.pi/2*math.pi*p['phi_w']**2/4
    rho_z=Asz/(geometry['bw']*p['s']) if area>0 else 0.
    ag=0. if p['fcm']>70 else p['ag']
    sxe=35*p['sx']/(ag+16) if p['tipo']=='Assente' else 300.
    base=dict(available=False,status='',checks={},capacity=math.nan,utilization=math.nan,Asx=Asx,area=area,Asz=Asz,sxe=sxe,ag=ag,
              rho_x=rho_x,rho_z=rho_z,fx=p['fx_mcft'],bw=geometry['bw'],z=geometry['z'])
    try:
        q=solve_panel(p['fcm'],p['fylm'],p['fywm'],p['Es'],rho_x,rho_z,p['fx_mcft'],sxe,p['eps_mcft_max'])
        # Verify sensitivity to the numerical stopping tolerance independently.
        fine=solve_panel(p['fcm'],p['fylm'],p['fywm'],p['Es'],rho_x,rho_z,p['fx_mcft'],sxe,p['eps_mcft_max'],tolerance=1e-10)
    except ModelError as exc:
        base['status']=str(exc)
        return base
    delta=abs(q['v']-fine['v'])/max(1.,abs(fine['v']))
    if delta>1e-5:
        base['status']='NON VALUTABILE: resistenza SMCFT non stabile al raffinamento della tolleranza'
        return base
    coarse_capacity=q['v']*area/1000;fine_capacity=fine['v']*area/1000
    if abs(p['VEd']-fine_capacity)<=abs(coarse_capacity-fine_capacity)+1e-8:
        base['status']='NON VALUTABILE: esito SMCFT vicino alla soglia non stabilizzato numericamente'
        return base
    q=fine;q['checks']['Stabilità tolleranza numerica']=delta<=1e-5
    q.update(tolerance_change=delta,capacity=q['v']*area/1000,utilization=p['VEd']*1000/(q['v']*area),
             Asx=Asx,area=area,Asz=Asz,bw=geometry['bw'],z=geometry['z'],ag=ag,available=True)
    q['checks']['Domanda di taglio']=p['VEd']<=q['capacity']+1e-8
    q['status']='VERIFICA SODDISFATTA' if all(q['checks'].values()) else 'VERIFICA NON SODDISFATTA'
    if p['metodo_z']=='Automatico 0,9d':q['status']='DA COMPLETARE: z DA EQUILIBRIO'
    return q


ROWS=[('fx','fx — Tensione normale nel pannello','MPa'),('Asx','Asx — Area longitudinale del pannello','mm²'),
      ('area','Aw — Area resistente bw × z','mm²'),('rho_x','ρx — Rapporto longitudinale nel pannello','—'),
      ('rho_z','ρz — Rapporto trasversale equivalente','—'),('eps_x','εx — Deformazione iterata alla resistenza','—'),
      ('beta','β — Fattore del calcestruzzo','—'),('theta','θ — Inclinazione campo compresso','°'),
      ('vc','vc — Contributo del calcestruzzo','MPa'),('vs','vs — Contributo trasversale mobilitato','MPa'),
      ('v','v — Tensione resistente limitata','MPa'),('v_limit','vlim — Limite campo compresso','MPa'),
      ('fsx','fsx — Tensione media longitudinale','MPa'),('fsxcr','fsx,cr — Tensione longitudinale alle fessure','MPa'),
      ('fsz','fsz — Tensione trasversale mobilitata','MPa'),('residual','Rε — Residuo dell’equazione governante','MPa'),
      ('iterations','niter — Iterazioni totali','—'),('capacity','VR,SMCFT — Resistenza del pannello','kN'),
      ('utilization','UR,SMCFT — Utilizzo del pannello','—')]
