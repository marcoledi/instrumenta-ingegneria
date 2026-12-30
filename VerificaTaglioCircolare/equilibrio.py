"""Equilibrio N-M a fibre; compressione positiva, momento positivo comprime il bordo superiore.
Solver monoassiale, validato tramite convergenza.py: parabola-rettangolo n=2, acciaio elastico perfettamente plastico.
Non sostituisce la verifica della sezione inscritta EC2 8.2.3(9).
"""
import math

def solve(p, slices=240):
 D=p['D'];R=D/2;rb=R-p['c']-p['phi_w']-p['phi_l']/2
 if p['costruzione']=='Nuovo':
  fc=min(.85,min(1,(40/p['fck'])**(1/3))*p['ktc'])*p['fck']/p['gamma_c'];fy=p['fyk']/p['gamma_s'];strength=p['fck']
 else:
  FC={'LC1':1.35,'LC2':1.2,'LC3':1}[p['LC']]
  fc=p['fcm']/FC/p['gamma_c'];fy=p['fylm']/FC/p['gamma_s'];strength=p['fcm']
 if strength>50:raise ValueError('Equilibrio N-M: prototipo limitato a resistenza del calcestruzzo ≤ 50 MPa')
 if not 0<p['eps_c2']<p['eps_cu'] or p['eps_su']<=fy/p['Es']:raise ValueError('Limiti di deformazione non coerenti')
 if abs(p['MEd'])<1e-6:raise ValueError('Equilibrio N-M: assegnare MEd diverso da zero; compressione/trazione uniforme non gestita dal trasferimento x-z')
 sign=1 if p['MEd']>0 else -1
 # Exact area of each circular slice; midpoint coordinate for stress quadrature.
 def primitive(y):return y*math.sqrt(max(0,R*R-y*y))+R*R*math.asin(max(-1,min(1,y/R)))
 dy=D/slices;fibres=[]
 for i in range(slices):
  lo=-R+i*dy;hi=lo+dy;fibres.append(((lo+hi)/2,primitive(hi)-primitive(lo)))
 bars=[(sign*rb*math.cos(2*math.pi*i/p['n_l']),sign*rb*math.sin(2*math.pi*i/p['n_l']),math.pi*p['phi_l']**2/4) for i in range(int(p['n_l']))]
 def concrete(e):
  if e<=0:return 0.
  return fc*(1-(1-min(e/p['eps_c2'],1))**2)
 def response(a,b,details=False):
  # a,b in permille; strain = (a+b*y/R)/1000
  forces=[]
  for y,A in fibres:forces.append((concrete((a+b*y/R)/1000)*A,y,'c'))
  steel=[]
  for y,x,A in bars:
   e=(a+b*y/R)/1000;stress=max(-fy,min(fy,p['Es']*e));f=stress*A
   forces.append((f-concrete(e)*A,y,'snet'));steel.append((f,y,x,A,e))
  n=sum(f for f,y,k in forces);mom=sum(f*y for f,y,k in forces)
  return (n,mom,forces,steel) if details else (n,mom)
 N=p['NEd']*1000;M=abs(p['MEd'])*1e6;ns=max(fc*math.pi*R*R,1);ms=ns*R
 def error(a,b):
  n,m=response(a,b);return ((n-N)/ns,(m-M)/ms)
 candidates=[]
 for initial in [(.1,.5),(.5,1),(-.5,2),(1,2),(-2,4)]:
  a,b=initial
  for it in range(65):
   u,v=error(a,b);norm=math.hypot(u,v)
   if norm<1e-9:break
   dt=1e-4;ua,va=error(a+dt,b);ub,vb=error(a,b+dt)
   j11=(ua-u)/dt;j12=(ub-u)/dt;j21=(va-v)/dt;j22=(vb-v)/dt;det=j11*j22-j12*j21
   if abs(det)<1e-15:break
   da=(-u*j22+j12*v)/det;db=(j21*u-j11*v)/det
   accepted=False
   for k in range(18):
    t=.5**k;aa=a+t*da;bb=b+t*db
    if abs(aa)+abs(bb)>100:continue
    if math.hypot(*error(aa,bb))<norm:a,b=aa,bb;accepted=True;break
   if not accepted:break
  if math.hypot(*error(a,b))<1e-8:candidates.append((a,b))
 if not candidates:raise ValueError('Equilibrio N-M non trovato: azioni oltre la capacità del modello o mancata convergenza; nessun valore x-z trasferito')
 a,b=min(candidates,key=lambda ab:abs(ab[0])+abs(ab[1]));n,m,forces,steel=response(a,b,True)
 ec=max((a-b)/1000,(a+b)/1000);es=max(abs(e) for f,y,x,A,e in steel)
 if ec>p['eps_cu']+1e-8 or es>p['eps_su']+1e-8:raise ValueError('VERIFICA N-M NON SODDISFATTA: limiti di deformazione superati; nessun valore x-z trasferito')
 if b<=1e-8:raise ValueError('Equilibrio N-M privo di curvatura positiva')
 x=R+R*a/b
 if not 0<x<D:raise ValueError('Sezione interamente compressa o tesa: trasferimento x-z non disponibile')
 # Net concrete compression + physical reinforcing steel, without counting displaced concrete twice.
 positive=[(f,y) for f,y,k in forces if f>0];negative=[(-f,y) for f,y,k in forces if f<0]
 C=sum(f for f,y in positive);T=sum(f for f,y in negative)
 if min(C,T)<1e-5:raise ValueError('Coppia interna compressione-trazione non disponibile')
 yc=sum(f*y for f,y in positive)/C;yt=sum(f*y for f,y in negative)/T;z=yc-yt
 bw=min(D-2*p['c']-p['phi_w'],2*math.sqrt(max(0,R*R-(R-x)**2)))
 Aeff=sum(A for f,y,xx,A,e in steel if y<R-x and abs(xx)<=bw/2)
 # Preliminary tension chord demand: compression-positive N; no web longitudinal steel reserved.
 nvd=p['VEd']*1000*p['cot'];ft=max(0,(abs(p['MEd'])*1e6-N*(yc+yt)/2)/z+(nvd-N)/2);ftcap=Aeff*fy
 return dict(x=x,z=z,N_internal=n/1000,M_internal=sign*m/1e6,residual_N=(n-N)/1000,residual_M=sign*(m-M)/1e6,
  C=C/1000,T=T/1000,y_compression=yc,y_tension=yt,eps_c_max=ec,eps_s_max=es,fcd=fc,fyd=fy,bw=bw,
  A_tension_effective=Aeff,chord_demand=ft/1000,chord_capacity=ftcap/1000,chord_ratio=ft/ftcap if ftcap else math.inf,
  strain_center=a/1000,curvature=b/(R*1000),slices=slices,status='EQUILIBRIO N-M TROVATO; DA VALIDARE NUMERICAMENTE',compression_side='Superiore' if sign>0 else 'Inferiore')
