"""Sezione inscritta circolare EC2:2024 8.2.3(8)-(9).
Modello statico a due corde ed anima compressa. Calotta di cls a tensione
uniforme <= fcd, senza contributo resistente delle barre compresse; barre
inferiori entro bw, senza armatura d'anima longitudinale riservata.
N positivo a compressione. M assegnato al centro del cerchio.
"""
import math


def segment(radius, base):
    """Area and first moment of a disk portion above horizontal base."""
    if base >= radius:return 0.,0.
    if base <= -radius:return math.pi*radius**2,0.
    root=math.sqrt(max(0.,radius**2-base**2))
    return radius**2*math.acos(base/radius)-base*root,2/3*root**3


def calculate(p,e,depth_steps=160):
    R=p['D']/2;rb=R-p['c']-p['phi_w']-p['phi_l']/2
    phi=p['phi_l'];ab=math.pi*phi**2/4;Dh=p['D']-2*p['c']-p['phi_w']
    sign=1 if p['MEd']>0 else -1
    bars=[dict(id=i,x=rb*math.sin(2*math.pi*i/p['n_l']),y=sign*rb*math.cos(2*math.pi*i/p['n_l']),area=ab) for i in range(int(p['n_l']))]
    lower=[b for b in bars if b['y']+phi/2 < -1e-8]
    # Include a bar only if its complete cross section is inside the web strip.
    widths=sorted(set(round(2*(abs(b['x'])+phi/2),8) for b in lower))
    N=p['NEd']*1000;M=abs(p['MEd'])*1e6;V=p['VEd']*1000;cot=p['cot']
    fc=e['fcd'];fy=e['fyd']
    FC={'LC1':1.35,'LC2':1.2,'LC3':1.}[p['LC']]
    fyw=p['fywk']/p['gamma_s'] if p['costruzione']=='Nuovo' else p['fywm']/FC/p['gamma_s']
    fchar=p['fck'] if p['costruzione']=='Nuovo' else p['fcm']/FC
    rho_min=.08*math.sqrt(fchar)/(p['fywk'] if p['costruzione']=='Nuovo' else p['fywm']/FC)*{'A':1,'B':.9,'C':.8}[p['classe_w']]
    rho_w=math.pi*p['phi_w']**2/4/(Dh*p['s']) if p['tipo']!='Assente' else 0.
    spiral_angle=math.degrees(math.atan(p['s']/(math.pi*Dh))) if p['tipo']=='Spirale' else 0.
    nu=p['nu']
    caps={}
    def cap_geometry(xs):
        if xs in caps:return caps[xs]
        base=R-xs;Ac,Qc=segment(R,base)
        for b in bars:
            a,q=segment(phi/2,base-b['y']);Ac-=a;Qc-=q+b['y']*a
        caps[xs]=(Ac,Qc)
        return Ac,Qc
    def trial(xs,index):
        # Compression cap occupies y >= R-xs, upper half only. Width never exceeds Dh.
        base=R-xs;Ac,Qc=cap_geometry(xs)
        if Ac<=0:return None
        yc=Qc/Ac
        selected=[b for b in lower if 2*(abs(b['x'])+phi/2)<=widths[index]+1e-6]
        Ast=sum(b['area'] for b in selected)
        if not Ast:return None
        yt=sum(b['y']*b['area'] for b in selected)/Ast
        bw=min(Dh,2*math.sqrt(max(0,R*R-base*base)),2*math.sqrt(max(0,R*R-yt*yt)))
        if index+1<len(widths):bw=min(bw,widths[index+1]-1e-5)
        if bw<widths[index]-1e-7:return None
        z=yc-yt;ym=(yc+yt)/2;Mlocal=M-N*ym
        if z<=0 or Mlocal<=0:return None
        nvd=V*cot
        T=Mlocal/z-(N-nvd)/2;C=Mlocal/z+(N-nvd)/2
        if min(C,T)<-1e-5:return None # no reversal of either chord in this implementation
        T=max(0.,T);C=max(0.,C);Tc=Ast*fy;Cc=Ac*fc
        vs=math.pi/2*rho_w*fyw*cot*bw*z  # (π/2) per staffe circolari, EN 1998-3 (A.14) (TCI-D2)
        vmax=nu*fc/(cot+1/cot)*bw*z
        vt=max(0.,2*(Tc-Mlocal/z+N/2)/cot)
        v_zero_c=max(0.,(N+2*Mlocal/z)/cot)
        cap=min(vs,vmax,vt,v_zero_c)
        min_v=max(0.,(N+2*Mlocal/z-2*Cc)/cot,(N-2*Mlocal/z)/cot)
        ratios={'tension_ratio':T/Tc,'compression_ratio':C/Cc,'web_ratio':V/vmax if vmax else math.inf,'stirrups_ratio':V/vs if vs else (0. if V==0 else math.inf)}
        # Reconstruct forces and moment including the axial web component.
        res_n=C-T+nvd-N
        res_m=C*yc-T*yt+nvd*ym-M
        bx=2*math.sqrt(max(0.,R*R-base*base));d=R-yt
        limit=(max(1.,2.5+.1*p['NEd']/p['VEd']) if p['VEd']>0 else 1.) if N<0 else (3. if N/(math.pi*R*R)>=3 and e['x']<.25*d else 2.5)
        limit*=.8 if p['classe_w']=='A' else 1.
        return dict(xsb=xs,cap_base=base,Ac_cap=Ac,yc=yc,yt=yt,web_mid=ym,M_local=Mlocal/1e6,bw=bw,bx=bx,z=z,d=d,Ast=Ast,
            Ft=T/1000,Fc=C/1000,Ft_Rd=Tc/1000,Fc_Rd=Cc/1000,Nvd=nvd/1000,
            V_Rd_s=vs/1000,V_Rd_max=vmax/1000,V_Rd_t=vt/1000,V_Rd_zero_c=v_zero_c/1000,V_min=min_v/1000,capacity=cap/1000,
            residual_N=res_n/1000,residual_M=res_m/1e6,selected_bars=[b['id'] for b in selected],rho_w=rho_w,rho_min=rho_min,
            cot_limit=limit,spiral_angle=spiral_angle,fcd=fc,fyd=fy,fywd=fyw,**ratios)
    best=None;best_depth=0;best_index=0
    def score(t):
        # Minimise governing utilisation for the assigned actions; ties favour larger shear capacity.
        return (max(t[k] for k in ('tension_ratio','compression_ratio','web_ratio','stirrups_ratio')),-t['capacity'])
    for i in range(len(widths)):
        for j in range(1,depth_steps):
            xs=R*j/depth_steps;t=trial(xs,i)
            if t is not None and (best is None or score(t)<score(best)):best,best_depth,best_index=t,xs,i
    if best is None:
        return dict(available=False,status='NON DISPONIBILE: NESSUNA GEOMETRIA NEL CAMPO RICERCATO',checks={},depth_steps=depth_steps)
    # Refine the best depth without changing its discrete set of tension bars.
    step=R/depth_steps
    for _ in range(5):
        for j in range(-8,9):
            xs=best_depth+j*step/8
            if not 0<xs<R:continue
            t=trial(xs,best_index)
            if t is not None and score(t)<score(best):best=t
        best_depth=best['xsb'];step/=4
    checks={
      'Corda tesa':best['tension_ratio']<=1+1e-8,
      'Corda compressa':best['compression_ratio']<=1+1e-8,
      'Biella compressa':best['web_ratio']<=1+1e-8,
      'Armatura trasversale':best['stirrups_ratio']<=1+1e-8,
      'Intervallo resistente del taglio':best['V_min']-1e-8<=p['VEd']<=best['capacity']+1e-8,
      'Equilibrio N e M':abs(best['residual_N'])<1e-5 and abs(best['residual_M'])<1e-5,
      'Geometria inscritta':best['bw']<=Dh+1e-7 and best['bw']<=best['bx']+1e-7,
      'Intervallo cot θ':1<=cot<=best['cot_limit']+1e-8,
      'Armatura minima':rho_w>=rho_min,
      'Inclinazione spirale':spiral_angle<=12,
    }
    if p['tipo']!='Spirale':checks.pop('Inclinazione spirale')
    # 8.2.3(11): do not silently extend the ordinary truss branch to high compression.
    high=N>V*cot+1e-5 and e['x']>.25*best['d']
    available=p['tipo']!='Assente' and not high
    status='VERIFICA SODDISFATTA' if all(checks.values()) else 'VERIFICA NON SODDISFATTA'
    if p['tipo']=='Assente':status='NON DISPONIBILE: MODELLO CON ARMATURA TRASVERSALE'
    elif high:status='NON DISPONIBILE: COMPRESSIONE ELEVATA — §8.2.3(11)'
    best.update(available=available,status=status,checks=checks,depth_steps=depth_steps,
                scope='Resistenza locale EC2 con armatura trasversale; esclusi ancoraggi e dettagli esecutivi',
                bar_positions=bars,compression_side='Superiore' if sign>0 else 'Inferiore',
                utilization=max(best[k] for k in ('tension_ratio','compression_ratio','web_ratio','stirrups_ratio')))
    return best
